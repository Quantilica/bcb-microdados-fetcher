"""O que já está no lake e a conversão membro a membro de um ZIP.

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import glob
import zipfile
from pathlib import Path

import pyarrow.parquet as pq
from quantilica.analytics.lake import (
    META_MEMBERS,
    ConvertResult,
    LakeWriter,
    footer_from_metadata,
    origin_matches,
    sha256_file,
)
from quantilica.analytics.lake_comum import membro_em_utf8, one_line
from quantilica.analytics.schema import DataContract
from quantilica.core.lake import LAYOUT_VERSION, composite_file_key, file_key

from bcb_microdados_fetcher.constants import SOURCE_ID
from bcb_microdados_fetcher.lake_comum import (
    _CONVERTER,
    ERROR_LIMIT,
    _avisar,
    _iter_members,
    contrato,
    logger,
)


def _registrada(
    dataset_dir: Path,
    key: str,
    digest: str,
    tipado: DataContract,
    layout_version: int = LAYOUT_VERSION,
) -> bool:
    """Se ``key`` já está no lake com este sha256, em qualquer partição ``ano=/mes=``.

    O mesmo teste de ``LakeWriter.is_current`` (``origin_matches``), sem precisar da
    partição, que só se conhece lendo os dados: lista as pastas que têm um Parquet
    dessa chave e confere o rodapé de cada uma (sha256, layout e o contrato tipado:
    versão e sha256 do TOML). Só diretório e rodapé do lake.
    """
    pattern = f"ano=*/mes=*/{glob.escape(key)}*.parquet"
    pastas = sorted({p.parent for p in dataset_dir.glob(pattern)})
    return any(
        origin_matches(
            d,
            key,
            digest,
            layout_version=layout_version,
            contract_version=tipado.version,
            contract=tipado,
        )
        for d in pastas
    )


def _em_dia(writer: LakeWriter, key: str, raw_file: Path) -> bool:
    """Se o lake do ``writer`` já tem ``key`` deste bruto (sempre falso com force)."""
    if writer.force:
        return False
    return _registrada(
        writer.dataset_dir,
        key,
        sha256_file(raw_file),
        contrato(writer.descriptor.dataset_id),
        writer.descriptor.layout_version,
    )


def _drop_superseded(
    dataset_dir: Path, raw_file: Path, keep: set[str], dataset_id: str
) -> list[Path]:
    """Apaga o Parquet que uma versao anterior do mesmo bruto gravou com outra chave.

    A chave do Parquet vem do nome do bruto e do membro: o BCB trocou o formato de
    alguns meses (``x@2023.csv`` virou ``x@2026.zip``), e a chave passou de ``x`` para
    ``x__x_csv``. A versao nova escreve a chave nova na mesma particao e o Parquet da
    chave antiga ficaria em duplicidade (``versao_duplicada``) com a origem superada.
    So sai o Parquet por membro deste dataset, de um bruto de mesma ``file_key`` (chave
    sem extensao e sem carimbo), cuja chave nao esta em ``keep`` (as chaves de todos os
    membros do bruto vigente). Devolve o que apagou.
    """
    base = file_key(raw_file).lower()
    gone = []
    for path in sorted(dataset_dir.glob(f"ano=*/mes=*/{glob.escape(base)}*.parquet")):
        stem = path.stem
        if stem in keep or not (stem == base or stem.startswith(f"{base}__")):
            continue
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            logger.warning("%s: %s ilegivel; mantido", dataset_id, path)
            continue
        if (
            meta.get("quantilica.source_id") != SOURCE_ID
            or meta.get("quantilica.dataset_id") != dataset_id
            or META_MEMBERS in meta
            or meta.get("quantilica.file_key") != stem
        ):
            continue
        path.unlink()
        gone.append(path)
        logger.warning(
            "%s: %s de versao anterior de %s removido", dataset_id, path, raw_file.name
        )
    return gone


def _convert_members(
    raw_file: Path,
    writer: LakeWriter,
    res: ConvertResult,
    label: str,
    encoding: str,
    build,
) -> None:
    """Converte cada membro com chave composta zip+membro (sem pular os demais).

    ``build(csv_path, member_name)`` devolve ``(lazyframe, partitions)`` ou ``None``.
    """
    # CSV solto já no lake: nem abre o arquivo para saber que não é um ZIP. Só vale
    # para .csv/.txt: o Parquet de um ZIP gravado com a chave do próprio ZIP (layout
    # anterior) não pode dar o ZIP por convertido, os membros ainda faltam.
    try:
        if raw_file.suffix.lower() in (".csv", ".txt") and _em_dia(
            writer, composite_file_key(raw_file, None).lower(), raw_file
        ):
            res.skipped += 1
            return
    except OSError as exc:
        logger.debug("%s %s: sha256 indisponível (%s)", label, raw_file.name, exc)
    try:
        members = _iter_members(raw_file)
    except (OSError, zipfile.BadZipFile) as exc:
        res.errors.append(f"{label} {raw_file.name}: ZIP ilegivel: {exc}")
        return
    for name in members:
        shown = name or raw_file.name
        key = composite_file_key(raw_file, name).lower()
        try:
            # Membro já no lake: não transcodifica nem monta o plano de leitura.
            if _em_dia(writer, key, raw_file):
                res.skipped += 1
                continue
            with membro_em_utf8(raw_file, name, encoding) as csv_path:
                built = build(csv_path, shown)
                if built is None:
                    continue
                lf, partitions = built
                tipado = contrato(writer.descriptor.dataset_id)
                if writer.is_current(
                    raw_file,
                    partitions=partitions,
                    file_key_name=key,
                    contract=tipado,
                ):
                    res.skipped += 1
                    continue
                written = writer.write_polars(
                    lf,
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
                f"Erro ao converter {label} {shown} em {raw_file.name}: "
                f"{one_line(exc, ERROR_LIMIT)}"
            )
