"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
import logging
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import typer
from quantilica.cli.sdk import CheckPlan, CheckPlanItem, FetcherApp, make_resolve_groups
from quantilica.core.http import HttpClient
from quantilica.core.registry import FetcherInfo
from quantilica.core.sync import FreshnessPolicy

from .catalog import GROUP_ALIASES, GROUPS, group_failures, list_datasets, resolve_group
from .client import bcb_client, olinda_page_fetcher
from .constants import MODO_RETRATO, OLINDA_ODATA_DATASETS
from .geracao import manter_geracao_vigente, versao_vigente_anterior
from .odata_sync import (
    OLINDA_ODATA_PROTOCOL,
    is_frozen,
    sync_olinda_entry,
    vigente_da_entrada,
)
from .storage import DataRepository

logger = logging.getLogger(__name__)

#: motivo (``skip-up-to-date``) do ``check`` para a geração já descartada.
MOTIVO_GERACAO_DESCARTADA = "geracao-descartada"
#: motivos do ``sync`` dos conjuntos OData (Focus, juros, agências, pagamentos e
#: SICOR) que não baixam nada novo.
MOTIVOS_ODATA = {
    "unchanged": "sem-mudanca",
    "frozen": "ano-congelado",
    "verified-today": "verificado-hoje",
    "empty": "sem-linhas",
}


def _is_odata(entry: dict[str, Any]) -> bool:
    return (entry.get("extra") or {}).get("protocol") == OLINDA_ODATA_PROTOCOL


resolve_groups = make_resolve_groups(GROUPS, GROUP_ALIASES)


def path_builder(
    output_dir: Path, entry: dict[str, Any], last_modified: dt.date | None
) -> Path:
    """Build local storage path for a dataset entry."""
    return DataRepository(output_dir).path_for_entry(entry, last_modified=last_modified)


class BcbMicrodadosApp(FetcherApp):
    """``FetcherApp`` do BCB.

    - Descarta download com data de geração anterior à da versão vigente.
    - Faz a falha de descoberta de um grupo pedido (listagem do ESTBAN ou do COSIF
      fora do ar, ``identificador`` mudado, formato novo) contar como erro do
      ``sync``: sem isso o grupo ficava sem arquivo e a saída era 0.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        #: grupo -> falhas de descoberta vistas ao listar os grupos pedidos.
        self._falhas_descoberta: dict[str, list[str]] = {}
        #: caminhos devolvidos por downloads cuja geração foi descartada; o
        #: gancho ``download_skip_reason`` os consome (threads de ``sync``).
        self._descartados: set[Path] = set()
        self._descartados_lock = threading.Lock()
        #: caminho -> motivo, das entradas OData que o ``sync`` não alterou.
        self._odata_pulados: dict[Path, str] = {}
        #: hoje (os testes trocam), para a janela de rebaixa e o congelamento.
        self.hoje: Callable[[], dt.date] = dt.date.today
        self.list_datasets = self.listar_grupo

    def listar_grupo(self, group: str) -> list[dict[str, Any]]:
        """``list_datasets`` que anota as falhas de descoberta do grupo pedido."""
        entries = list_datasets(group)
        for canon in resolve_group(group) or [group]:
            falhas = group_failures(canon)
            if falhas:
                self._falhas_descoberta[canon] = falhas
                for falha in falhas:
                    logger.error("BCB: descoberta do grupo %s falhou: %s", canon, falha)
            else:
                self._falhas_descoberta.pop(canon, None)
        return entries

    def check_datasets(
        self,
        entries: list[dict[str, Any]],
        output_dir: Path,
        workers: int = 4,
    ) -> CheckPlan:
        """Verifica o frescor; com falha de descoberta num grupo pedido, sai 1.

        Na coleta em modo de plano o ``check`` e o ``sync --from-plan`` são
        processos separados, e o segundo não lista grupo: a falha de descoberta só
        chega ao código de saída se o ``check`` falhar. Sem plano gravado, quem
        opera cai no ``sync`` completo, que conta ``descoberta:<grupo>`` e sai 3 ou 1.
        """
        falhas, self._falhas_descoberta = self._falhas_descoberta, {}
        if falhas:
            for grupo, causas in sorted(falhas.items()):
                logger.error(
                    "BCB: check abortado, descoberta do grupo %s falhou: %s",
                    grupo,
                    "; ".join(causas),
                )
            raise typer.Exit(1)
        return super().check_datasets(entries, output_dir, workers)

    def check_entry(self, entry: dict[str, Any], output_dir: Path) -> CheckPlanItem:
        """Veredito do host, com o motivo ``geracao-descartada`` quando cabe.

        As entradas OData (Focus e juros) não têm ``HEAD``, ``ETag`` nem
        ``Last-Modified``: o veredito sai do arquivo local (ano congelado ou já
        verificado hoje) e não faz requisição.

        Se o arquivo do carimbo não existe, o sidecar dá o frescor por em dia
        (``manifest-fresh``) e há uma versão anterior do mesmo arquivo, o download
        daquela geração foi descartado por ser mais velho que a vigente. O motivo
        diz isso ao plano: quem reclassifica o plano por histórico pode mantê-lo
        como ``skip``; quem não o conhece o trata como qualquer
        ``skip-up-to-date``.
        """
        if _is_odata(entry):
            return self._check_odata(entry, output_dir)
        item = super().check_entry(entry, output_dir)
        if item.action != "skip-up-to-date" or item.reason != "manifest-fresh":
            return item
        local = Path(item.local_path)
        if local.exists() or versao_vigente_anterior(local) is None:
            return item
        return replace(item, reason=MOTIVO_GERACAO_DESCARTADA)

    def _check_odata(self, entry: dict[str, Any], output_dir: Path) -> CheckPlanItem:
        spec = OLINDA_ODATA_DATASETS[str(entry["base_id"])]
        novo = self.path_builder(output_dir, entry, self.hoje())
        # o vigente é a versão mais recente (outro carimbo); sem nenhuma, a de hoje.
        # Retrato: o da posição mais recente (o nome da posição de hoje só se conhece
        # depois da consulta); dia sem posição nova não é lacuna nem erro do check.
        local = vigente_da_entrada(spec, novo) or novo
        motivo = is_frozen(spec, entry.get("year"), local, self.hoje())
        if motivo is not None:
            action, reason = "skip-up-to-date", MOTIVOS_ODATA.get(motivo, motivo)
        else:
            action = "download"
            if not local.exists():
                reason = "not-present"
            elif spec.modo == MODO_RETRATO:
                reason = "consulta-diaria"
            else:
                reason = "janela-de-rebaixa"
        year = entry.get("year")
        return CheckPlanItem(
            dataset=str(entry.get("group") or entry.get("id")),
            id=str(entry["id"]),
            url=str(entry["url"]),
            partition=str(year) if year is not None else None,
            local_path=str(local),
            remote_etag=None,
            remote_last_modified=None,
            remote_size=None,
            local_exists=local.exists(),
            action=action,
            reason=reason,
            entry=dict(entry),
        )

    def download_entry(
        self,
        entry: dict[str, Any],
        output_dir: Path,
        *,
        dry_run: bool = False,
        progress: Any = None,
        force: bool = False,
    ) -> Path:
        """Baixa uma entrada; as OData (Focus e juros) pelo sync incremental."""
        if not _is_odata(entry):
            return super().download_entry(
                entry, output_dir, dry_run=dry_run, progress=progress, force=force
            )
        spec = OLINDA_ODATA_DATASETS[str(entry["base_id"])]
        path = self.path_builder(output_dir, entry, self.hoje())
        if dry_run:
            return path
        client = cast(HttpClient, self.client)  # o Olinda é HTTP
        outcome = sync_olinda_entry(
            olinda_page_fetcher(client, spec.url),
            spec,
            entry.get("year"),
            path,
            previous=vigente_da_entrada(spec, path),
            today=self.hoje(),
            force=force,
            source_id=self.source_id,
            producer=self.name,
            progress=progress,
        )
        motivo = MOTIVOS_ODATA.get(outcome.status)
        if motivo is not None:
            with self._descartados_lock:
                self._odata_pulados[outcome.path] = motivo
        return outcome.path

    def download_datasets(
        self,
        entries: list[dict[str, Any]],
        output_dir: Path,
        workers: int = 4,
        *,
        force: bool = False,
    ) -> tuple[int, int, list[tuple[str, str]]]:
        """Baixa as entradas e soma, aos erros, as falhas de descoberta pendentes.

        Cada grupo com falha de descoberta entra como um erro ``descoberta:<grupo>``
        com as causas: o ``sync`` sai 3 (algo baixou) ou 1 (nada baixou) e o
        ``--summary-json`` traz o grupo e a causa.
        """
        falhas, self._falhas_descoberta = self._falhas_descoberta, {}
        downloaded, total, errors = super().download_datasets(
            entries, output_dir, workers, force=force
        )
        erros_descoberta = [
            (f"descoberta:{grupo}", "; ".join(causas))
            for grupo, causas in sorted(falhas.items())
        ]
        return downloaded, total + len(erros_descoberta), errors + erros_descoberta

    def _download_file(self, url: str, output: Path, *args: Any, **kwargs: Any) -> Path:
        saved = Path(super()._download_file(url, output, *args, **kwargs))
        final = manter_geracao_vigente(saved)
        if final != saved:
            with self._descartados_lock:
                self._descartados.add(final)
        return final

    def download_skip_reason(self, entry: dict[str, Any], path: Path) -> str | None:
        """Motivo do descarte, se o download devolveu a versão vigente anterior.

        Consome o registro: o arquivo baixado tinha geração anterior e não foi
        mantido, então a entrada não conta como baixada (nem como erro).
        """
        with self._descartados_lock:
            if Path(path) in self._descartados:
                self._descartados.discard(Path(path))
                return MOTIVO_GERACAO_DESCARTADA
            return self._odata_pulados.pop(Path(path), None)


fetcher = BcbMicrodadosApp(
    name="bcb-microdados",
    help=(
        "Microdados do Banco Central (SCR, ESTBAN, COSIF, Pix, Focus, taxas de juros, "
        "agências, meios de pagamento, crédito rural)"
    ),
    info=FetcherInfo(
        id="bcb-microdados",
        nome=(
            "Banco Central - Microdados (SCR, ESTBAN, COSIF, Pix, Focus, juros, "
            "agências, meios de pagamento, SICOR)"
        ),
        aliases=("bcb_microdados",),
        orgao="Banco Central do Brasil (BCB)",
        licenca="Open Data Commons Open Database License (ODbL)",
        homepage="https://dadosabertos.bcb.gov.br/",
        cadencia="monthly",
        dominio="financas",
    ),
    groups_dict=GROUPS,
    aliases_dict=GROUP_ALIASES,
    list_datasets=list_datasets,
    path_builder=path_builder,
    default_output=Path("/data/bcb-microdados"),
    freshness_policy=FreshnessPolicy.HEAD_FALLBACK_GET,
    client=bcb_client(),
)


def convert(
    input_dir: Path,
    lake_dir: Path,
    *,
    dataset: list[str] | None = None,
    force: bool = False,
) -> Any:
    """Converte arquivos brutos de bcb-microdados para o lake Hive (Parquet)."""
    try:
        from bcb_microdados_fetcher import lake
    except ImportError as exc:
        raise ImportError(
            "Conversão para o lake requer o extra 'analysis'. "
            "Instale com: quantilica install bcb-microdados --extra analysis"
        ) from exc
    return lake.converter.convert(input_dir, lake_dir, datasets=dataset, force=force)


fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app
