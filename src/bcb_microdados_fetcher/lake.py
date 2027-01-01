"""Conversor do bruto do BCB para o lake Hive em Parquet tipado.

O Parquet é tipado (``quantilica.schema_version`` 2). Cada dataset tem um contrato de
colunas, empacotado em ``contratos/<dataset_id>.columns.toml`` e lido por
:func:`contrato`: ele dá o nome de cada coluna do lake, casa-o com o cabeçalho da fonte
(``nome_na_fonte``) e diz como cada valor é lido (datas ``AAAA-MM-DD`` ou ``AAAAMM``,
vírgula decimal, sentinelas, flags ``S``/``N``). O conversor lê o bruto como texto,
faz só o que não cabe num contrato (desdobrar o ESTBAN em formato longo, derivar
``em_sigilo``, ``simbolo_moeda`` e ``plano_contas``, juntar membros do COSIF) e o motor
tipa. Coluna que o contrato não declara é erro; valor que não converte, também, acima
da tolerância do contrato.

Este módulo é a fachada: guarda o :class:`BcbMicrodadosLakeConverter` e reexporta o que
mora nos módulos ``lake_*``, divididos por assunto. Trocar um nome aqui não muda o que
aqueles módulos enxergam; troque onde ele é usado.
"""

from __future__ import annotations

import codecs  # noqa: F401
import datetime as dt  # noqa: F401
import glob  # noqa: F401
import json  # noqa: F401
import logging  # noqa: F401
import os  # noqa: F401
import re  # noqa: F401
import tempfile  # noqa: F401
import zipfile
from collections import Counter
from collections.abc import Sequence
from contextlib import ExitStack  # noqa: F401
from dataclasses import dataclass  # noqa: F401
from pathlib import Path
from typing import Any, cast  # noqa: F401

try:
    import polars as pl  # noqa: F401
    import pyarrow.parquet as pq  # noqa: F401
    from quantilica.analytics.lake import (
        META_MEMBERS,  # noqa: F401
        ConvertResult,
        GroupMember,  # noqa: F401
        LakeWriter,
        footer_from_metadata,  # noqa: F401
        origin_matches,  # noqa: F401
        sha256_file,
    )
    from quantilica.analytics.lake_comum import (
        C1_ERRORS,  # noqa: F401
        load_packaged_contract,  # noqa: F401
        membro_em_utf8,
        membros_csv,  # noqa: F401
        nome_simples,  # noqa: F401
        one_line,
    )
    from quantilica.analytics.lake_nomes import chave_de_casamento  # noqa: F401
    from quantilica.analytics.lake_tipos import TiposError, conform_polars  # noqa: F401
    from quantilica.analytics.schema import DataContract, parse_type  # noqa: F401
    from quantilica.core.lake import (
        LAYOUT_VERSION,  # noqa: F401
        SCHEMA_VERSION,
        DatasetDescriptor,
        Planned,
        composite_file_key,
        file_key,
        partition_dir,  # noqa: F401
        partition_types_for,
        select_current,
    )
except ImportError as exc:
    raise ImportError(
        "bcb_microdados_fetcher.lake requer o extra 'analysis': "
        "uv add 'bcb-microdados-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from bcb_microdados_fetcher.lake_comum import (  # noqa: F401
    _CHUNK,
    _CONVERTER,
    _COSIF_HEADER_PREFIXES,
    CONTRACTS_PACKAGE,
    COSIF_CONVERTER_VERSION,
    COSIF_PARTITION_KEYS,
    DATASETS,
    ENCODINGS,
    ERROR_LIMIT,
    ODATA_DATASETS,
    OLINDA_DATASETS,
    RETRATO_PARTITION_KEYS,
    _achar,
    _avisar,
    _aviso,
    _extract_year_month,
    _first_value,
    _iter_members,
    _menciona_csv,
    _preamble_skip,
    _scan,
    contrato,
    logger,
)
from bcb_microdados_fetcher.lake_cosif_grupos import (  # noqa: F401
    _convert_cosif_groups,
    _cosif_do_lake,
    _CosifMember,
    _drop_stale_groups,
    _group_member,
    _legacy_cosif_cleanup,
    _nunca_lida,
    _report_legacy_cosif,
)
from bcb_microdados_fetcher.lake_cosif_leitura import (  # noqa: F401
    _PEEK_LIMITS,
    CosifInfo,
    _cosif_build,
    _cosif_peek,
    _head_as_utf8,
    _identify_cosif_segmento,
)
from bcb_microdados_fetcher.lake_inventario import (  # noqa: F401
    _EMPTY_MEMBER_MAX,
    _NO_DATA_MARK,
    _cosif_is_header_only,
    _csv_text_has_rows,
    _dataset_do_bruto,
    _e_scr,
    _is_data_line,
)
from bcb_microdados_fetcher.lake_membros import (  # noqa: F401
    _convert_members,
    _drop_superseded,
    _em_dia,
    _registrada,
)
from bcb_microdados_fetcher.lake_mensal import (  # noqa: F401
    _PERIODO,
    _em_sigilo,
    _estban_build,
    _parse_verbete,
    _periodo_do_nome,
    _scr_build,
)
from bcb_microdados_fetcher.lake_olinda import (  # noqa: F401
    _OLINDA_VAZIO_MAX,
    _alias,
    _ano_da_chave,
    _odata_do_arquivo,
    _olinda_vazio,
    _read_odata,
    _read_olinda,
    _read_retrato,
)

from . import __version__  # noqa: F401
from .constants import (
    COSIF_SEGMENTOS,
    ESTBAN_DATASETS,
    MODO_RETRATO,
    OLINDA_ODATA_DATASETS,
    PIX_DATASET,  # noqa: F401
    SCR_DATASET,
    SCR_SUBREGIAO_DATASET,  # noqa: F401
    SOURCE_ID,
    OlindaDataset,
    moeda_for_date,  # noqa: F401
)
from .odata_sync import data_do_retrato, read_rows  # noqa: F401


class BcbMicrodadosLakeConverter:
    """Universal Hive Lake converter for BCB SCR, ESTBAN, and COSIF datasets."""

    def __init__(self, source_id: str = SOURCE_ID) -> None:
        self.source_id = source_id

    def datasets(self) -> list[str]:
        """Return available dataset identifiers."""
        return list(DATASETS)

    def convert(
        self,
        input_dir: Path,
        lake_dir: Path,
        *,
        datasets: Sequence[str] | None = None,
        force: bool = False,
    ) -> ConvertResult:
        res = ConvertResult()
        input_path = Path(input_dir)
        lake_path = Path(lake_dir)

        if not input_path.exists():
            return res

        target_datasets = set(datasets or DATASETS)

        # Initialize writers
        writers: dict[str, LakeWriter] = {}
        for olinda_ds in OLINDA_DATASETS:
            if olinda_ds in target_datasets:
                writers[olinda_ds] = LakeWriter(
                    lake_path / self.source_id / olinda_ds,
                    DatasetDescriptor(
                        source_id=self.source_id,
                        dataset_id=olinda_ds,
                        alias=_alias(olinda_ds),
                        partition_keys=["ano", "mes"],
                        partition_types=partition_types_for(["ano", "mes"]),
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
        for odata_ds in ODATA_DATASETS:
            if odata_ds in target_datasets:
                spec_ds = OLINDA_ODATA_DATASETS[odata_ds]
                if spec_ds.modo == MODO_RETRATO:
                    keys = list(RETRATO_PARTITION_KEYS)
                else:
                    keys = [] if spec_ds.key is None else ["ano"]
                writers[odata_ds] = LakeWriter(
                    lake_path / self.source_id / odata_ds,
                    DatasetDescriptor(
                        source_id=self.source_id,
                        dataset_id=odata_ds,
                        alias=_alias(odata_ds),
                        partition_keys=keys,
                        partition_types=partition_types_for(keys),
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
        for mensal_ds in (SCR_DATASET, *ESTBAN_DATASETS):
            if mensal_ds in target_datasets:
                writers[mensal_ds] = LakeWriter(
                    lake_path / self.source_id / mensal_ds,
                    DatasetDescriptor(
                        source_id=self.source_id,
                        dataset_id=mensal_ds,
                        alias=_alias(mensal_ds),
                        partition_keys=["ano", "mes"],
                        partition_types=partition_types_for(["ano", "mes"]),
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
        if "cosif" in target_datasets:
            writers["cosif"] = LakeWriter(
                lake_path / self.source_id / "cosif",
                DatasetDescriptor(
                    source_id=self.source_id,
                    dataset_id="cosif",
                    alias="cosif",
                    partition_keys=COSIF_PARTITION_KEYS,
                    partition_types=partition_types_for(COSIF_PARTITION_KEYS),
                    schema_version=SCHEMA_VERSION,
                ),
                force=force,
            )

        # Find current raw files
        all_raw_files = [f for f in input_path.rglob("*") if f.is_file()]
        # ``select_current`` devolve o mesmo tipo que recebe; o TypeVar restrito a
        # ``PurePath`` faz o pyright ler ``PurePath``.
        active_files = cast("list[Path]", select_current(all_raw_files))

        # Formatos gemeos de uma mesma publicacao (x@D.csv e x@D.zip) ficam os dois:
        # um nao substitui o outro, entao a limpeza de chaves antigas nao se aplica.
        gemeos = {
            k
            for k, n in Counter(
                file_key(f).lower()
                for f in active_files
                if not f.name.endswith(".manifest.json")
            ).items()
            if n > 1
        }

        cosif_files: list[Path] = []
        for raw_file in active_files:
            # Sidecar de manifesto não é dado (nenhum ramo o convertia).
            if raw_file.name.endswith(".manifest.json"):
                continue
            fname = raw_file.name.lower()
            parent = raw_file.parent.name.lower()

            # 0a. Focus e taxas de juros (JSON por conjunto e ano): pasta do dataset
            if parent in OLINDA_ODATA_DATASETS:
                self._convert_odata(raw_file, writers, res)
            # 0. Olinda (JSON mensal): o dataset é a pasta do bruto
            elif parent in OLINDA_DATASETS:
                if parent in writers:
                    self._convert_olinda(raw_file, parent, writers[parent], res)
            # 1. SCR.data
            elif _e_scr(raw_file):
                if SCR_DATASET in writers:
                    self._convert_scr(raw_file, writers[SCR_DATASET], res)
            # 2. ESTBAN (uma pasta por dataset)
            elif parent in ESTBAN_DATASETS:
                if parent in writers:
                    self._convert_estban(raw_file, parent, writers[parent], res, gemeos)
            # 3. COSIF files
            elif (
                "cosif" in fname
                or "cosif" in parent
                or any(m["sufixo"].lower() in fname for m in COSIF_SEGMENTOS.values())
            ):
                if "cosif" in writers:
                    cosif_files.append(raw_file)

        # O cosif e agrupado por segmento e mes: so depois de ver todos os brutos.
        if cosif_files:
            _convert_cosif_groups(cosif_files, writers["cosif"], res)
        if "cosif" in writers:
            _report_legacy_cosif(writers["cosif"].dataset_dir, res)

        return res

    def _convert_olinda(
        self, raw_file: Path, dataset: str, writer: LakeWriter, res: ConvertResult
    ) -> None:
        """Converte o JSON mensal de uma função OData do Olinda."""
        try:
            if _em_dia(writer, file_key(raw_file), raw_file):
                res.skipped += 1
                return
            if _olinda_vazio(raw_file):
                logger.warning(
                    "%s %s: a API ainda não publicou este mês (value vazio); pulado",
                    dataset,
                    raw_file.name,
                )
                res.skipped += 1
                return
            df, partitions = _read_olinda(raw_file, dataset)
            tipado = contrato(dataset)
            if writer.is_current(raw_file, partitions=partitions, contract=tipado):
                res.skipped += 1
                return
            written = writer.write_polars(
                df,
                src=raw_file,
                partitions=partitions,
                contract=tipado,
                converter=_CONVERTER,
            )
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {dataset} {raw_file.name}: "
                f"{one_line(exc, ERROR_LIMIT)}"
            )
            return
        if written.status == "skipped":
            res.skipped += 1
        else:
            res.converted += 1
            _avisar(res, raw_file.name, written.cast_nulls)

    def _convert_retrato(
        self,
        raw_file: Path,
        spec: OlindaDataset,
        writers: dict[str, LakeWriter],
        res: ConvertResult,
    ) -> None:
        """Converte o JSON de um retrato (uma posição) para a partição da data dela.

        Um Parquet por arquivo de posição, em ``ano=AAAA/mes=MM``; o retrato de outro
        dia é outro arquivo e não é tocado. ``data_posicao`` (``date``) vem da coluna
        ``Posicao`` das linhas, que precisa ser a data do nome do arquivo.
        """
        writer = writers.get(spec.dataset)
        if writer is None:  # dataset fora desta tarefa
            return
        posicao = data_do_retrato(spec, raw_file)
        if posicao is None:
            res.errors.append(
                f"Erro ao converter {spec.dataset} {raw_file.name}: nome fora do "
                f"padrão {spec.dataset}_AAAA-MM-DD@AAAAMMDD.json (a data é a da "
                f"posição, coluna {spec.posicao}); retrato do formato antigo precisa "
                "ser renomeado, ver a página do dataset"
            )
            return
        partitions = {"ano": posicao.year, "mes": posicao.month}
        tipado = contrato(spec.dataset)
        try:
            if writer.is_current(raw_file, partitions=partitions, contract=tipado):
                res.skipped += 1
                return
            df = _read_retrato(raw_file, spec, posicao)
            written = writer.write_polars(
                df,
                src=raw_file,
                partitions=partitions,
                contract=tipado,
                converter=_CONVERTER,
            )
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {spec.dataset} {raw_file.name}: "
                f"{one_line(exc, ERROR_LIMIT)}"
            )
            return
        if written.status == "skipped":
            res.skipped += 1
        else:
            res.converted += 1
            _avisar(res, raw_file.name, written.cast_nulls)

    def _convert_odata(
        self, raw_file: Path, writers: dict[str, LakeWriter], res: ConvertResult
    ) -> None:
        """Converte o JSON de um ano de um conjunto do Focus ou das taxas de juros."""
        spec_retrato = OLINDA_ODATA_DATASETS[raw_file.parent.name.lower()]
        if spec_retrato.modo == MODO_RETRATO:
            self._convert_retrato(raw_file, spec_retrato, writers, res)
            return
        achado = _odata_do_arquivo(raw_file)
        if achado is None:
            logger.warning("%s: nome fora do padrão do grupo; ignorado", raw_file)
            return
        spec, ano = achado
        writer = writers.get(spec.dataset)
        if writer is None:  # dataset fora desta tarefa
            return
        partitions = {} if ano is None else {"ano": ano}
        tipado = contrato(spec.dataset)
        try:
            if writer.is_current(raw_file, partitions=partitions, contract=tipado):
                res.skipped += 1
                return
            df, partitions = _read_odata(raw_file, spec, ano)
            written = writer.write_polars(
                df,
                src=raw_file,
                partitions=partitions,
                contract=tipado,
                converter=_CONVERTER,
            )
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {spec.dataset} {raw_file.name}: "
                f"{one_line(exc, ERROR_LIMIT)}"
            )
            return
        if written.status == "skipped":
            res.skipped += 1
        else:
            res.converted += 1
            _avisar(res, raw_file.name, written.cast_nulls)

    def inventory(self, input_dir: Path) -> list[Planned]:
        """Um ``Planned`` por arquivo bruto: o dataset que ele alimenta, ou por que não.

        Segue a mesma divisão do ``convert``: as versões anteriores de um arquivo
        (``@AAAAMMDD`` menor) vêm como ``superado``; o que nenhum conjunto reivindica
        (documento, imagem, arquivo temporário) vem como ``nao_tabular``; o COSIF de um
        mês sem nenhuma linha de dados (só preâmbulo e cabeçalho, ou só a linha-aviso
        "NAO EXISTE DADOS PARA ESTE SEGMENTO") vem como ``vazio``, e também o JSON
        mensal do Olinda que o BCB ainda não publicou (``{"value": []}``). Os sidecars
        ``.manifest.json`` não são dados e ficam de fora.
        """
        input_path = Path(input_dir)
        arquivos = sorted(
            f
            for f in input_path.rglob("*")
            if f.is_file()
            and not f.name.endswith((".manifest.json", ".tmp"))
            and not f.name.startswith(".")
        )
        vigentes = set(cast("list[Path]", select_current(arquivos)))
        planned: list[Planned] = []
        for path in arquivos:
            if path not in vigentes:
                planned.append(Planned(path, skip_reason="superado"))
                continue
            dataset = _dataset_do_bruto(path)
            if dataset is None:
                planned.append(Planned(path, skip_reason="nao_tabular"))
            elif dataset == "cosif" and _cosif_is_header_only(path):
                # mes publicado so com cabecalho (ou so com a linha-aviso de
                # "sem dados"): nao ha o que converter
                planned.append(Planned(path, dataset=dataset, skip_reason="vazio"))
            elif dataset in OLINDA_DATASETS and _olinda_vazio(path):
                # o convert o pula; sem isto a auditoria cobraria um Parquet
                planned.append(Planned(path, dataset=dataset, skip_reason="vazio"))
            else:
                planned.append(Planned(path, dataset=dataset))
        return planned

    def _convert_scr(
        self, raw_file: Path, writer: LakeWriter, res: ConvertResult
    ) -> None:
        """Convert SCR.data files (annual ZIP or monthly CSV)."""
        _convert_members(
            raw_file, writer, res, "SCR", ENCODINGS[SCR_DATASET], _scr_build
        )

    def _convert_estban(
        self,
        raw_file: Path,
        dataset: str,
        writer: LakeWriter,
        res: ConvertResult,
        gemeos: frozenset[str] | set[str] = frozenset(),
    ) -> None:
        """Convert ESTBAN files (``dataset``: município ou agência) to long format.

        Um membro sem linhas (cabeçalho só) é gravado como Parquet vazio, com o
        esquema: o bruto vigente é isso, e sem o Parquet o arquivo ficaria sem
        cobertura e o Parquet da versão anterior, superado, sem ser substituído.
        Depois de gravar, o Parquet que uma versão anterior do mesmo bruto deixou
        com outra chave (CSV solto que virou ZIP) é removido.
        """
        try:
            members = _iter_members(raw_file)
        except (OSError, zipfile.BadZipFile) as exc:
            res.errors.append(f"ESTBAN {raw_file.name}: ZIP ilegivel: {exc}")
            return

        keep = {composite_file_key(raw_file, n).lower() for n in members}
        limpar = file_key(raw_file).lower() not in gemeos
        erros_antes = len(res.errors)
        # Se algum membro do bruto está ou foi gravado no dataset.
        tocado = False
        digest = None
        for name in members:
            shown = name or raw_file.name
            key = composite_file_key(raw_file, name).lower()
            try:
                # Membro já no lake (município ou agência, em qualquer partição):
                # não transcodifica nem lê. Se está no dataset de outra tarefa, não
                # é desta (como no caminho completo, que o ignora sem contar).
                if not writer.force:
                    digest = digest or sha256_file(raw_file)
                    if _registrada(
                        writer.dataset_dir,
                        key,
                        digest,
                        contrato(dataset),
                        writer.descriptor.layout_version,
                    ):
                        res.skipped += 1
                        tocado = True
                        continue
                with membro_em_utf8(raw_file, name, ENCODINGS[dataset]) as csv_path:
                    lf_final, partitions = _estban_build(csv_path, shown, raw_file.name)
                    tocado = True
                    tipado = contrato(dataset)
                    if writer.is_current(
                        raw_file,
                        partitions=partitions,
                        file_key_name=key,
                        contract=tipado,
                    ):
                        res.skipped += 1
                        continue
                    written = writer.write_polars(
                        lf_final,
                        src=raw_file,
                        partitions=partitions,
                        file_key_name=key,
                        contract=tipado,
                        converter=_CONVERTER,
                    )
                if written.status == "skipped":
                    res.skipped += 1
                else:
                    res.converted += 1
                    _avisar(res, shown, written.cast_nulls)
            except Exception as exc:
                res.errors.append(
                    f"Erro ao converter ESTBAN {shown} em {raw_file.name}: "
                    f"{one_line(exc, ERROR_LIMIT)}"
                )

        # Só depois de todos os membros do bruto no lake, sem erro: um membro que
        # falhou ainda pode precisar do Parquet da versão anterior. Vale também na
        # reexecução, em que cada membro já está no lake e o laço acima só pula.
        if limpar and tocado and len(res.errors) == erros_antes:
            _drop_superseded(writer.dataset_dir, raw_file, keep, dataset)


converter = BcbMicrodadosLakeConverter()
