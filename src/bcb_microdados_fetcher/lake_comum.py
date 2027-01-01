"""Constantes, logger, contratos e a leitura básica de membros e CSV.

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import logging
import re
import zipfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import polars as pl
from quantilica.analytics.lake import ConvertResult
from quantilica.analytics.lake_comum import load_packaged_contract, membros_csv
from quantilica.analytics.lake_nomes import chave_de_casamento
from quantilica.analytics.schema import DataContract

from bcb_microdados_fetcher import __version__
from bcb_microdados_fetcher.constants import (
    ESTBAN_DATASETS,
    OLINDA_ODATA_DATASETS,
    PIX_DATASET,
    SCR_DATASET,
    SCR_SUBREGIAO_DATASET,
)

#: datasets dos conjuntos OData do Olinda (Focus, juros, agências, meios de pagamento e
#: SICOR), um por conjunto. A
#: pasta do bruto de cada um tem o mesmo nome (o grupo do ``sync``).
ODATA_DATASETS = tuple(OLINDA_ODATA_DATASETS)
DATASETS = [
    SCR_DATASET,
    *ESTBAN_DATASETS,
    "cosif",
    PIX_DATASET,
    SCR_SUBREGIAO_DATASET,
    *ODATA_DATASETS,
]
#: datasets Olinda (JSON mensal); identificados pelo diretório do grupo, exato.
OLINDA_DATASETS = (PIX_DATASET, SCR_SUBREGIAO_DATASET)


logger = logging.getLogger("bcb_microdados_fetcher.lake")

# Encoding declarado por dataset (igual em todos os membros do ZIP). Decodificacao
# estrita: byte invalido vira erro contado do membro, nunca U+FFFD.
ENCODINGS = {
    SCR_DATASET: "utf-8",
    **dict.fromkeys(ESTBAN_DATASETS, "latin-1"),
    "cosif": "cp1252",
}
#: Particao do cosif: um Parquet por segmento e mes (``write_group``).
COSIF_PARTITION_KEYS = ["segmento", "ano", "mes"]
#: Versao gravada em cada membro do grupo do cosif; suba-a quando mudar o que decide o
#: grupo de um membro (segmento, mes, nome do grupo) ou o filtro de membros: o build
#: sem mudanca so confere sha256 e versoes, nunca recalcula o destino. A versao do
#: esquema de colunas e a do contrato (``contrato("cosif").version``).
COSIF_CONVERTER_VERSION = "2"
CONTRACTS_PACKAGE = "bcb_microdados_fetcher"
_CHUNK = 1 << 20
_CONVERTER = f"bcb-microdados-fetcher {__version__}"


def _menciona_csv(nome: str) -> bool:
    """Membro de dados do BCB: ``.csv`` em qualquer parte do nome, sem caixa."""
    return ".csv" in nome.lower()


def contrato(dataset_id: str) -> DataContract:
    """Contrato de colunas empacotado de ``dataset_id`` (em cache).

    O contrato é ``contratos/<dataset_id>.columns.toml`` dentro do pacote, lido por
    :mod:`importlib.resources` para valer também a partir de uma wheel.

    Raises:
        FileNotFoundError: O dataset não tem contrato empacotado.
        ContratoInvalido: O contrato quebra as regras de um contrato tipado.
    """
    return load_packaged_contract(CONTRACTS_PACKAGE, dataset_id)


#: Corte, em caracteres, da mensagem de erro no relatório da conversão.
ERROR_LIMIT = 900


def _aviso(arquivo: str, falhas: dict[str, int]) -> str:
    """Aviso de valores que não casaram com o tipo e viraram nulo (dentro do limite)."""
    colunas = ", ".join(f"{c}: {n}" for c, n in sorted(falhas.items()))
    return f"{arquivo}: valores fora do tipo do contrato viraram nulo ({colunas})"


def _avisar(res: ConvertResult, arquivo: str, falhas: dict[str, int]) -> None:
    """Registra em ``res.warnings`` as falhas de cast que o contrato tolerou."""
    if falhas := {c: n for c, n in falhas.items() if n}:
        aviso = _aviso(arquivo, falhas)
        logger.warning(aviso)
        res.warnings.append(aviso)


def _iter_members(raw_file: Path, *, require_zip: bool = False) -> list[str | None]:
    """Membros: nomes do ZIP, ``[None]`` para CSV solto, ``[]`` se ignorado.

    Com ``require_zip``, um arquivo ``.zip`` sem a assinatura ``PK`` (vazio, ou uma
    página HTML baixada no lugar) é ``BadZipFile``, não um arquivo ignorado.
    """
    names = membros_csv(raw_file, _menciona_csv)
    if names is not None:
        return list(names)
    if raw_file.suffix.lower() in (".csv", ".txt"):
        return [None]
    if require_zip and raw_file.suffix.lower() == ".zip":
        raise zipfile.BadZipFile(
            f"{raw_file.name} nao tem a assinatura de ZIP (PK): "
            f"{raw_file.stat().st_size} bytes, vazio ou nao e um ZIP"
        )
    return []


def _preamble_skip(csv_path: Path, prefixes: tuple[str, ...]) -> int:
    """Linhas de preambulo antes do cabecalho (prefixos), olhando as 15 primeiras."""
    with open(csv_path, encoding="utf-8", newline="") as fh:
        for idx, line in enumerate(fh):
            if idx >= 15:
                break
            if any(line.strip().startswith(p) for p in prefixes):
                return idx
    return 0


#: prefixos que marcam a linha de cabecalho do COSIF (o preambulo vem antes dela)
_COSIF_HEADER_PREFIXES = ("#DATA_BASE", "#DATA", "DATA;", "DATA_BASE", "#")


def _scan(csv_path: Path, *, skip_rows: int = 0) -> pl.LazyFrame:
    """CSV do bruto (UTF-8, ponto e vírgula) inteiro como texto: o contrato tipa."""
    return pl.scan_csv(
        csv_path,
        separator=";",
        skip_rows=skip_rows,
        infer_schema=False,
        encoding="utf8",
    )


def _first_value(lf: pl.LazyFrame, col: str) -> Any:
    return lf.select(pl.col(col).first()).collect().item()


def _achar(colunas: Sequence[str], nome: str) -> str | None:
    """A coluna do cabeçalho que casa com ``nome`` (sem caixa, acento nem pontuação)."""
    chave = chave_de_casamento(nome)
    return next((c for c in colunas if chave_de_casamento(c) == chave), None)


def _extract_year_month(val: Any) -> tuple[int, int]:
    """Extract (year, month) from date string, integer, or filename."""
    s = str(val or "").strip()
    # Match YYYY-MM or YYYYMM
    m = re.search(r"(\d{4})[-_]?(\d{2})", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    # Fallback to year only
    y = re.search(r"(\d{4})", s)
    if y:
        return int(y.group(1)), 1
    return 2000, 1


#: partição do retrato: um Parquet por arquivo de posição, em ``ano=``/``mes=`` da data
#: da posição (o ``LakeWriter`` particiona pelo arquivo, nunca pelo valor da linha).
RETRATO_PARTITION_KEYS = ["ano", "mes"]
