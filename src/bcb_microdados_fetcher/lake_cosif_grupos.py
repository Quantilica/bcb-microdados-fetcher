"""Grupos do COSIF (um Parquet por segmento e mês) e a limpeza do que ficou para trás.

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import json
import zipfile
from collections.abc import Sequence
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import polars as pl
import pyarrow.parquet as pq
from quantilica.analytics.lake import (
    META_MEMBERS,
    ConvertResult,
    GroupMember,
    LakeWriter,
    footer_from_metadata,
    sha256_file,
)
from quantilica.analytics.lake_comum import membro_em_utf8, one_line
from quantilica.analytics.lake_tipos import TiposError, conform_polars
from quantilica.analytics.schema import parse_type
from quantilica.core.lake import composite_file_key, partition_dir

from bcb_microdados_fetcher.constants import SOURCE_ID
from bcb_microdados_fetcher.lake_comum import (
    _CONVERTER,
    COSIF_CONVERTER_VERSION,
    COSIF_PARTITION_KEYS,
    ENCODINGS,
    ERROR_LIMIT,
    _avisar,
    _iter_members,
    contrato,
    logger,
)
from bcb_microdados_fetcher.lake_cosif_leitura import (
    CosifInfo,
    _cosif_build,
    _cosif_peek,
)


@dataclass
class _CosifMember:
    raw_file: Path
    name: str | None
    shown: str
    key: str
    sha256: str
    info: CosifInfo


def _legacy_cosif_cleanup(
    dataset_dir: Path, members: Sequence[_CosifMember], dataset_id: str = "cosif"
) -> int:
    """Apaga os Parquets por membro do layout anterior (``segmento=/ano=/<chave>``).

    Cada membro publicado num grupo tinha, antes, o proprio Parquet em
    ``segmento=X/ano=AAAA/<chave>.parquet``, com a mesma chave de arquivo. So esse
    arquivo, escrito por este dataset e nao agrupado, e apagado: o grupo traz todas
    as linhas do membro (inclusive as de uma versao anterior do mesmo bruto, que ele
    substitui). Qualquer outro Parquet da pasta fica. Devolve quantos apagou.
    """
    removed = 0
    for m in members:
        legacy_dir = dataset_dir / f"segmento={m.info.segmento}" / f"ano={m.info.ano}"
        path = legacy_dir / f"{m.key}.parquet"
        if not path.is_file():
            continue
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            logger.warning("cosif: %s ilegivel; mantido", path)
            continue
        if (
            meta.get("quantilica.source_id") != SOURCE_ID
            or meta.get("quantilica.dataset_id") != dataset_id
            or META_MEMBERS in meta
        ):
            logger.warning("cosif: %s nao e um Parquet por membro deste dataset", path)
            continue
        path.unlink()
        removed += 1
    return removed


def _drop_stale_groups(directory: Path, keep: set[str], dataset_id: str) -> list[Path]:
    """Apaga, na pasta de um mes, os arquivos agrupados que nenhum grupo atual gera.

    Acontece quando o esquema de um membro muda e o grupo muda de chave: o arquivo
    com a chave antiga traria as mesmas linhas em duplicidade.
    """
    gone = []
    for path in sorted(directory.glob("*.parquet")):
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            continue
        if (
            meta.get("quantilica.source_id") == SOURCE_ID
            and meta.get("quantilica.dataset_id") == dataset_id
            and META_MEMBERS in meta
            and meta.get("quantilica.file_key") not in keep
        ):
            path.unlink()
            gone.append(path)
            logger.warning("cosif: grupo obsoleto %s removido", path)
    return gone


def _cosif_do_lake(
    raw_files: Sequence[Path], writer: LakeWriter, res: ConvertResult
) -> bool:
    """Decide só por sidecars e rodapés se o cosif já está em dia no lake.

    Para cada membro dos brutos (só o índice do ZIP é aberto), procura-o nos
    membros dos arquivos agrupados do lake com o sha256 e as versões de agora e
    confere cada arquivo agrupado com ``is_current_group`` (membros que o rodapé
    lista, sem órfãos), sem ``_cosif_peek`` nem transcodificação. Membro sem
    registro só entra se, olhado de perto, é vazio ou sem dados do mês; se tem
    dados (novo, ou mudou), ou qualquer coisa falha, devolve ``False`` com ``res``
    intacto e o caminho completo roda. Em caso de sucesso faz a mesma contagem e
    a mesma limpeza dele.
    """
    if writer.force:
        return False
    tipado = contrato("cosif")
    dataset_dir = writer.dataset_dir
    grupos: dict[Path, tuple[str, dict[str, dict[str, Any]]]] = {}
    por_chave: dict[str, list[Path]] = {}
    for path in sorted(dataset_dir.glob("segmento=*/ano=*/mes=*/*.parquet")):
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            return False
        if (
            meta.get("quantilica.source_id") != SOURCE_ID
            or meta.get("quantilica.dataset_id") != "cosif"
            or META_MEMBERS not in meta
        ):
            continue
        entradas = json.loads(meta[META_MEMBERS])
        grupos[path] = (meta.get("quantilica.file_key", ""), entradas)
        for key in entradas:
            por_chave.setdefault(key, []).append(path)

    brutos: dict[str, tuple[Path, str]] = {}  # chave -> (arquivo, sha256)
    sem_registro: list[tuple[Path, str | None, str]] = []
    try:
        for raw_file in sorted(raw_files):
            names = _iter_members(raw_file, require_zip=True)
            digest = sha256_file(raw_file) if names else ""
            for name in names:
                key = composite_file_key(raw_file, name).lower()
                destinos = por_chave.get(key, [])
                entrada = grupos[destinos[0]][1][key] if len(destinos) == 1 else None
                if (
                    entrada is not None
                    and entrada.get("origin_sha256") == digest
                    and entrada.get("contract_version") == tipado.version
                    and entrada.get("converter_version") == COSIF_CONVERTER_VERSION
                ):
                    brutos[key] = (raw_file, digest)
                elif destinos:
                    return False  # mudou ou está em mais de um arquivo
                else:
                    sem_registro.append((raw_file, name, name or raw_file.name))
        # Sem registro: só vale se não há dados do mês (vazio, "NAO EXISTE DADOS").
        for raw_file, name, shown in sem_registro:
            if _cosif_peek(raw_file, name, shown) is not None:
                return False
    except Exception:
        return False

    contados = 0
    conferidos: list[tuple[Path, str, dict[str, Any], list[str]]] = []
    for path, (group_key, entradas) in grupos.items():
        membros = [k for k in entradas if k in brutos]
        if not membros:
            continue
        try:
            rel = path.relative_to(dataset_dir).parts
            valores = dict(p.split("=", 1) for p in rel[:-1])
            partitions = {
                "segmento": valores["segmento"],
                "ano": int(valores["ano"]),
                "mes": valores["mes"],
            }
        except (ValueError, KeyError):
            return False
        if (
            list(valores) != COSIF_PARTITION_KEYS
            or partition_dir(dataset_dir, partitions) != path.parent
            or group_key != path.stem
        ):
            return False
        gm = [
            GroupMember(
                brutos[k][0], _nunca_lida, key=k, sha256=brutos[k][1], contract=tipado
            )
            for k in membros
        ]
        if not writer.is_current_group(
            group_key,
            gm,
            partitions=partitions,
            contract_version=tipado.version,
            converter_version=COSIF_CONVERTER_VERSION,
            prune=True,
        ):
            return False
        contados += len(gm)
        conferidos.append((path, group_key, partitions, membros))

    res.skipped += contados
    keep_por_pasta: dict[Path, set[str]] = {}
    for path, group_key, partitions, chaves in conferidos:
        keep_por_pasta.setdefault(path.parent, set()).add(group_key)
        _legacy_cosif_cleanup(
            dataset_dir,
            [
                _CosifMember(
                    brutos[k][0],
                    None,
                    "",
                    k,
                    brutos[k][1],
                    CosifInfo(partitions["segmento"], partitions["ano"], 0),
                )
                for k in chaves
            ],
        )
    for pasta, keep in keep_por_pasta.items():
        _drop_stale_groups(pasta, keep, "cosif")
    return True


def _nunca_lida() -> pl.LazyFrame:
    raise AssertionError("membro lido durante a checagem de grupo em dia")


def _convert_cosif_groups(
    raw_files: Sequence[Path], writer: LakeWriter, res: ConvertResult
) -> None:
    """Converte o cosif: um Parquet por segmento e mes (``write_group``).

    O membro de um ZIP so se sabe de que mes e segmento e depois de olhar o inicio
    dele (``_cosif_peek``); os membros do mesmo segmento e mes viram o grupo
    ``cosif_<segmento>_<AAAAMM>``. Todos os membros passam pelo mesmo contrato
    (``contratos/cosif.columns.toml``), entao as variantes de cabecalho da fonte
    (com ou sem ``ATRIBUTO``, ``AGENCIA``, ``REALIZAVEL ATE 3M``...) cabem num grupo so:
    a coluna que um membro nao traz fica nula. Com algum membro ilegivel, o grupo nao
    descarta os membros ausentes da lista (``prune=False``): nao se sabe a que grupo
    ele pertencia.
    """
    if _cosif_do_lake(raw_files, writer, res):
        return
    tipado = contrato("cosif")
    members: list[_CosifMember] = []
    inspection_failed = False
    for raw_file in sorted(raw_files):
        try:
            names = _iter_members(raw_file, require_zip=True)
            digest = sha256_file(raw_file) if names else ""
        except (OSError, zipfile.BadZipFile) as exc:
            res.errors.append(f"COSIF {raw_file.name}: ZIP ilegivel: {exc}")
            inspection_failed = True
            continue
        for name in names:
            shown = name or raw_file.name
            try:
                info = _cosif_peek(raw_file, name, shown)
            except Exception as exc:
                res.errors.append(
                    f"Erro ao converter COSIF {shown} em {raw_file.name}: "
                    f"{one_line(exc, ERROR_LIMIT)}"
                )
                inspection_failed = True
                continue
            if info is None:
                continue
            key = composite_file_key(raw_file, name).lower()
            members.append(_CosifMember(raw_file, name, shown, key, digest, info))

    by_month: dict[tuple[str, int, int], list[_CosifMember]] = {}
    for m in sorted(members, key=lambda m: m.key):
        by_month.setdefault((m.info.segmento, m.info.ano, m.info.mes), []).append(m)

    partitions_done: dict[Path, tuple[set[str], bool]] = {}
    # Uma conexão DuckDB para todos os grupos (``LakeWriter.session()``), em vez
    # de uma por grupo; fecha ao fim do laço, antes da limpeza.
    with writer.session():
        for (segmento, ano, mes), group in sorted(by_month.items()):
            group_key = f"cosif_{segmento}_{ano:04d}{mes:02d}"
            partitions = {"segmento": segmento, "ano": ano, "mes": f"{mes:02d}"}
            target = writer.dataset_dir / "/".join(
                f"{k}={v}" for k, v in partitions.items()
            )
            keep, ok = partitions_done.setdefault(target, (set(), True))
            keep.add(group_key)
            try:
                options = {
                    "partitions": partitions,
                    "contract_version": tipado.version,
                    "converter_version": COSIF_CONVERTER_VERSION,
                    "prune": not inspection_failed,
                }
                # Antes de decodificar qualquer CSV: o mes que ja esta no lake com os
                # mesmos brutos e o mesmo contrato e pulado sem tipar nada.
                leves = [
                    GroupMember(
                        m.raw_file,
                        _nunca_lida,
                        key=m.key,
                        sha256=m.sha256,
                        contract=tipado,
                    )
                    for m in group
                ]
                if writer.is_current_group(group_key, leves, **options):
                    res.skipped += len(group)
                else:
                    with ExitStack() as stack:
                        gm = [_group_member(m, stack, res) for m in group]
                        # O arquivo do mes tem um esquema so: a coluna do contrato que o
                        # membro nao traz (omitida dele) fica nula nas linhas dele.
                        written = writer.write_group(
                            group_key,
                            gm,
                            converter=_CONVERTER,
                            schema={
                                f.name: parse_type(f.tipo or "")
                                for f in tipado.fields
                                if f.name not in partitions
                            },
                            **options,
                        )
                    res.converted += len(written.written)
                    res.skipped += len(written.kept)
            except Exception as exc:
                partitions_done[target] = (keep, False)
                res.errors.append(
                    f"Erro ao converter COSIF {group_key}: {one_line(exc, ERROR_LIMIT)}"
                )
                continue
            _legacy_cosif_cleanup(writer.dataset_dir, group)
    if not inspection_failed:
        for target, (keep, ok) in partitions_done.items():
            if ok:
                _drop_stale_groups(target, keep, "cosif")


def _report_legacy_cosif(dataset_dir: Path, res: ConvertResult) -> None:
    """Lista, em ``errors``, os Parquets do layout antigo que sobraram.

    O layout anterior gravava ``segmento=X/ano=AAAA/<chave>.parquet`` direto na
    pasta do ano. O que a migracao nao substituiu (ZIP fora do bruto visto, mes sem
    dados, arquivo ilegivel ou de outro dataset, erro de leitura ou de gravacao) fica
    no lake e e listado, com o caminho, para o operador decidir; nada e apagado.
    """
    if not dataset_dir.is_dir():
        return
    for path in sorted(dataset_dir.glob("segmento=*/ano=*/*.parquet")):
        res.errors.append(
            f"cosif: Parquet do layout antigo (um por arquivo de origem, fora de "
            f"mes=) mantido; o ZIP de origem ({path.stem}) nao foi convertido nesta "
            "execucao (ausente do bruto visto, sem dados ou com erro acima) ou o "
            f"arquivo nao e deste dataset; apague a mao se for residuo: {path}"
        )


def _group_member(m: _CosifMember, stack: ExitStack, res: ConvertResult) -> GroupMember:
    """Membro do grupo, ja tipado pelo contrato do cosif.

    O CSV decodificado fica vivo na ``stack`` ate o grupo ser gravado. Valor que nao
    casa com o tipo vira nulo dentro do limite do contrato (e entra em
    ``res.warnings``); acima dele, ou com coluna que o contrato nao declara, o erro
    do motor sobe com a coluna e os exemplos.
    """
    csv_path = stack.enter_context(
        membro_em_utf8(m.raw_file, m.name, ENCODINGS["cosif"])
    )
    built = _cosif_build(csv_path, m.shown)
    if built is None:
        raise ValueError(f"{m.shown}: sem linhas na conversao completa")
    if built[1] != m.info:
        raise ValueError(f"{m.shown}: segmento ou mes mudaram na leitura")
    lf = built[0]
    if "data_base" in lf.collect_schema().names():
        # Um membro e um mes: so a primeira linha define a pasta, entao as
        # outras tem de concordar (senao o mes seria gravado na pasta errada).
        esperado = f"{m.info.ano:04d}{m.info.mes:02d}"
        meses = (
            lf.select(pl.col("data_base").str.slice(0, 6).drop_nulls().unique().sort())
            .collect()
            .to_series()
            .to_list()
        )
        if set(meses) != {esperado}:
            raise ValueError(
                f"{m.shown}: mais de uma data_base no mesmo arquivo "
                f"({len(meses)} meses: {', '.join(meses[:6])}); a primeira "
                f"linha e de {esperado}. Arquivo nao gravado"
            )
    tipado = contrato("cosif")
    try:
        conforme = conform_polars(lf, tipado, partition_keys=COSIF_PARTITION_KEYS)
    except TiposError as exc:
        raise ValueError(f"{m.shown}: {exc}") from exc
    _avisar(res, m.shown, dict(conforme.cast_nulls))
    return GroupMember(
        m.raw_file,
        conforme.data,
        key=m.key,
        sha256=m.sha256,
        contract=tipado,
        cast_nulls=conforme.cast_nulls,
        cast_report=conforme.cast_report,
        missing_columns=conforme.missing,
    )
