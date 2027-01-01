"""Leitura de um membro do COSIF: segmento, mês e colunas.

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import codecs
import os
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import polars as pl
from quantilica.analytics.lake_comum import C1_ERRORS, membro_em_utf8, nome_simples

from bcb_microdados_fetcher.constants import COSIF_SEGMENTOS, moeda_for_date
from bcb_microdados_fetcher.lake_comum import (
    _COSIF_HEADER_PREFIXES,
    ENCODINGS,
    _extract_year_month,
    _first_value,
    _preamble_skip,
    _scan,
)


def _identify_cosif_segmento(filename: str) -> str:
    """Identify COSIF segment from filename or path."""
    name_upper = filename.upper()
    for slug, meta in COSIF_SEGMENTOS.items():
        sufixo = meta["sufixo"].upper()
        pasta = meta["pasta"].upper()
        if sufixo in name_upper or pasta in name_upper or slug.upper() in name_upper:
            return slug
    return "bancos"


@dataclass(frozen=True)
class CosifInfo:
    """Onde um membro do cosif cai: segmento e mes do grupo ``cosif_<seg>_<AAAAMM>``."""

    segmento: str
    ano: int
    mes: int


def _cosif_build(csv_path: Path, name: str) -> tuple[pl.LazyFrame, CosifInfo] | None:
    """Le o CSV do cosif (UTF-8) como texto e devolve o ``LazyFrame`` e a particao.

    As variantes de cabecalho da fonte (``DATA`` ou ``#DATA_BASE``, ``COD_CONGL`` ou
    ``COD.CONGLOMERADO``...) chegam ao contrato com o mesmo nome. ``None`` para
    arquivo sem linhas ou marcador de mes sem dados.
    """
    skip = _preamble_skip(csv_path, _COSIF_HEADER_PREFIXES)
    lf = _scan(csv_path, skip_rows=skip)
    if lf.head(1).collect().height == 0:
        return None

    col_map = {}
    for c in lf.collect_schema().names():
        norm = nome_simples(c.lstrip("#").strip(), manter="+")
        if norm in ("data", "data_base"):
            col_map[c] = "data_base"
        elif norm in ("nome_instituicao", "nomeinstituicao"):
            col_map[c] = "nome_instituicao"
        elif norm in ("nome_conta", "nomeconta"):
            col_map[c] = "nome_conta"
        elif norm in ("cod_congl", "cod_conglomerado"):
            col_map[c] = "cod_congl"
        elif norm in ("nome_congl", "nome_conglomerado"):
            col_map[c] = "nome_congl"
        else:
            col_map[c] = norm
    lf = lf.rename(col_map)
    cols = lf.collect_schema().names()

    # Layout de largura fixa (conglomerados 2007-2010): texto com espacos de
    # preenchimento e SALDO com espaco no lugar do sinal (" 0000...,18").
    lf = lf.with_columns(pl.col(pl.String).str.strip_chars())

    segmento = _identify_cosif_segmento(name)
    if "data_base" in cols:
        primeiro = _first_value(lf, "data_base")
        # Marcador de mes sem dados (consorcios 2009-2010): uma linha so,
        # "200901 **** NAO EXISTE DADOS PARA ESTE SEGMENTO DATA**** H".
        if "NAO EXISTE DADOS" in str(primeiro).upper():
            return None
        ano, mes = _extract_year_month(primeiro)
    else:
        ano, mes = _extract_year_month(name)

    plano = "cosif_2025" if ano >= 2025 else "cosif_1988"
    if "conta" in cols and plano == "cosif_1988":
        # L8: comeca com '00' e tem 10 digitos no plano antigo
        lf = lf.with_columns(
            pl.when(
                pl.col("conta").str.starts_with("00")
                & (pl.col("conta").str.len_chars() == 10)
            )
            .then(pl.col("conta").str.slice(2))
            .otherwise(pl.col("conta"))
            .alias("conta")
        )

    lf = lf.with_columns(
        pl.lit(moeda_for_date(ano, mes)).alias("simbolo_moeda"),
        pl.lit(plano).alias("plano_contas"),
    )
    return lf, CosifInfo(segmento, ano, mes)


def _head_as_utf8(
    path: Path, name: str | None, encoding: str, limit: int, dest: Path
) -> bool:
    """Grava em ``dest`` o inicio do CSV em UTF-8, cortado na ultima quebra de linha.

    Devolve ``True`` se leu o arquivo inteiro (nao cortou nada).
    """
    enc = encoding.lower()
    errors = C1_ERRORS if enc in ("cp1252", "windows-1252") else "strict"
    codec = "utf-8-sig" if enc in ("utf-8", "utf8") else encoding
    decoder = codecs.getincrementaldecoder(codec)(errors=errors)

    def read(fh) -> tuple[str, bool]:
        raw = fh.read(limit + 1)
        whole = len(raw) <= limit
        text = decoder.decode(raw[:limit], final=whole)
        if not whole:
            text = text[: text.rfind("\n") + 1]
        return text, whole

    if name is None:
        with open(path, "rb") as fh:
            text, whole = read(fh)
    else:
        with zipfile.ZipFile(path) as zf, zf.open(name) as fh:
            text, whole = read(fh)
    dest.write_text(text, encoding="utf-8", newline="")
    return whole


_PEEK_LIMITS = (1 << 16, 1 << 21)


def _cosif_peek(raw_file: Path, name: str | None, shown: str) -> CosifInfo | None:
    """Segmento, mes e esquema de um membro lendo so o inicio do arquivo.

    E o que decide o grupo do membro antes de qualquer decodificacao completa. Usa
    o mesmo ``_cosif_build`` da conversao, sobre o inicio do CSV; se o inicio nao
    basta (so preambulo e cabecalho, ou erro de leitura), tenta um trecho maior e,
    por fim, o arquivo inteiro. ``None``: arquivo vazio ou mes sem dados.
    """
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
    ) as tmp:
        head = Path(tmp) / "inicio.csv"
        for limit in _PEEK_LIMITS:
            whole = _head_as_utf8(raw_file, name, ENCODINGS["cosif"], limit, head)
            try:
                built = _cosif_build(head, shown)
            except Exception:
                if whole:
                    raise
                continue
            if built is not None:
                return built[1]
            if whole:
                return None
    with membro_em_utf8(raw_file, name, ENCODINGS["cosif"]) as csv_path:
        built = _cosif_build(csv_path, shown)
    return built[1] if built else None
