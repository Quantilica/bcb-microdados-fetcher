"""Typer plugin for quantilica-cli integration."""

from __future__ import annotations

import datetime as dt
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

from quantilica.cli.discovery import DiscoveryFailure, DiscoverySpec
from quantilica.cli.sdk import CheckPlanItem, FetcherApp, make_resolve_groups
from quantilica.core.http import HttpClient
from quantilica.core.lazy_convert import lazy_lake_convert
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
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        #: caminhos devolvidos por downloads cuja geração foi descartada; o
        #: gancho ``download_skip_reason`` os consome (threads de ``sync``).
        self._descartados: set[Path] = set()
        self._descartados_lock = threading.Lock()
        #: caminho -> motivo, das entradas OData que o ``sync`` não alterou.
        self._odata_pulados: dict[Path, str] = {}
        #: hoje (os testes trocam), para a janela de rebaixa e o congelamento.
        self.hoje: Callable[[], dt.date] = dt.date.today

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


def _falhas_de_descoberta(grupo: str) -> list[DiscoveryFailure]:
    """Falhas de descoberta do grupo canônico, no formato do gancho do host.

    O catálogo entrega cada falha já como ``item: causa``.
    """
    return [
        DiscoveryFailure(group=grupo, item="", error=f) for f in group_failures(grupo)
    ]


# Listagem do ESTBAN ou do COSIF que falha conta como erro do ``sync`` (3 ou 1).
# O ``check`` sai 1 sem gravar plano: ``check`` e ``sync --from-plan`` são
# processos separados e o segundo não lista grupo; sem plano, quem opera cai no
# ``sync`` completo, que conta ``descoberta:<grupo>``.
fetcher.discovery_report(
    DiscoverySpec(
        failures=_falhas_de_descoberta,
        groups=lambda grupo: resolve_group(grupo) or [grupo],
        on_check="abort",
        max_causes=None,
    )
)


convert = lazy_lake_convert(
    "bcb_microdados_fetcher",
    install_name="bcb-microdados",
    doc="Converte arquivos brutos de bcb-microdados para o lake Hive (Parquet).",
)


fetcher.command_convert(convert)
fetcher.command_pipeline(convert)


app = fetcher.app
