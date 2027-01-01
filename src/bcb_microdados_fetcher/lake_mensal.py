"""Leitura dos CSV mensais do SCR.data e do ESTBAN.

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import re
from pathlib import Path

import polars as pl
from quantilica.analytics.lake_comum import nome_simples

from bcb_microdados_fetcher.constants import moeda_for_date
from bcb_microdados_fetcher.lake_comum import (
    _achar,
    _extract_year_month,
    _first_value,
    _preamble_skip,
    _scan,
)


def _parse_verbete(col_str: str) -> tuple[str, str]:
    """Separa codigo e nome de uma coluna de verbete ESTBAN ja normalizada.

    "verbete_110_disponibilidades" -> ("110", "disponibilidades")
    "461+467+468_outras" -> ("461+467+468", "outras")
    "verbete_141_corresp_exterior_+_verbete_142_corresp_pais"
        -> ("141+142", "corresp_exterior+corresp_pais")
    """
    codigos, nomes = [], []
    for parte in col_str.split("+"):
        m = re.fullmatch(r"_*(?:verbete_)?(\d{3})(?:_(.*?))?_*", parte)
        if not m:
            return col_str, ""
        codigos.append(m.group(1))
        if m.group(2):
            nomes.append(m.group(2))
    return "+".join(codigos), "+".join(nomes)


def _em_sigilo(coluna: str | None) -> pl.Expr:
    """``em_sigilo`` do SCR: ``"S"`` quando o número de operações é ``-1``.

    A fonte grava ``-1`` em ``numero_de_operacoes`` quando o recorte tem poucas
    operações (sigilo estatístico). O contrato transforma o ``-1`` em nulo; esta coluna
    guarda a informação de que o nulo é sigilo.
    """
    if coluna is None:
        return pl.lit("N").alias("em_sigilo")
    return (
        pl.when(pl.col(coluna).str.strip_chars() == "-1")
        .then(pl.lit("S"))
        .otherwise(pl.lit("N"))
        .alias("em_sigilo")
    )


_PERIODO = re.compile(r"(?<!\d)((?:19|20)\d{2})[-_]?(0[1-9]|1[0-2])(?!\d)")


def _periodo_do_nome(*nomes: str) -> tuple[int, int] | None:
    """``(ano, mes)`` do primeiro nome com ``AAAAMM`` ou ``AAAA-MM``, ou ``None``.

    Só vale a data inteira (mes de 01 a 12): sem ela não ha período a inferir, e
    quem chama deve falhar em vez de cair num ano padrão.
    """
    for nome in nomes:
        m = _PERIODO.search(nome.split("@")[0])  # o carimbo @AAAAMMDD não é período
        if m:
            return int(m.group(1)), int(m.group(2))
    return None


def _scr_build(csv_path: Path, name: str) -> tuple[pl.LazyFrame, dict[str, int]] | None:
    """CSV mensal do SCR.data como texto, com ``em_sigilo``, e a particao.

    ``None`` para arquivo sem linhas. A particao vem da primeira ``data_base`` (na falta
    da coluna, do nome do membro).
    """
    lf = _scan(csv_path)
    if lf.head(1).collect().height == 0:
        return None
    cols = lf.collect_schema().names()
    data_base = _achar(cols, "data_base")
    if data_base is not None:
        ano, mes = _extract_year_month(_first_value(lf, data_base))
    else:
        ano, mes = _extract_year_month(name)
    lf = lf.with_columns(_em_sigilo(_achar(cols, "numero_de_operacoes")))
    return lf, {"ano": ano, "mes": mes}


def _estban_build(
    csv_path: Path, shown: str, raw_name: str
) -> tuple[pl.LazyFrame, dict[str, int]]:
    """CSV do ESTBAN como texto, em formato longo, e a particao ``ano``/``mes``.

    A fonte e larga (uma coluna ``VERBETE_<codigo>_<nome>`` por conta); o formato longo
    tem uma linha por conta, com ``codigo_verbete``, ``nome_verbete``, ``valor`` e
    ``simbolo_moeda``. Um membro sem linhas (so o cabecalho) da um quadro vazio com as
    mesmas colunas.

    Raises:
        ValueError: membro sem linhas e sem ``AAAAMM`` no nome do membro nem do bruto.
    """
    skip = _preamble_skip(csv_path, ("#DATA_BASE", "#DATA", "DATA_BASE", "#"))
    lf = _scan(csv_path, skip_rows=skip)
    lf = lf.rename(
        {
            c: nome_simples(c.lstrip("#").strip(), manter="+")
            for c in lf.collect_schema().names()
        }
    )
    cols = lf.collect_schema().names()

    if "agencia" in cols:
        # A fonte antepoe um apóstrofo (marca de texto de planilha).
        lf = lf.with_columns(pl.col("agencia").str.strip_prefix("'").alias("agencia"))

    # Texto com espacos de preenchimento ("COMERCINHO      ").
    lf = lf.with_columns(pl.col(pl.String).str.strip_chars())
    # Contagem de agencias (so no arquivo por municipio): atributo da
    # linha, nao verbete; sem isto viravam verbete_codigo "agen_*".
    dim_candidates = {
        "data_base",
        "cnpj",
        "nome_instituicao",
        "agencia",
        "codmun",
        "municipio",
        "uf",
        "codmun_ibge",
        "agen_esperadas",
        "agen_processadas",
    }
    id_cols = [c for c in cols if c in dim_candidates]
    verbete_cols = [c for c in cols if c not in dim_candidates]

    primeiro = _first_value(lf, "data_base") if "data_base" in cols else None
    if primeiro:
        ano, mes = _extract_year_month(primeiro)
    else:
        # Sem linhas não há data-base: o período vem do nome do
        # membro e, na falta dele, do nome do bruto. Sem data em
        # nenhum dos dois não se adivinha a partição.
        periodo = _periodo_do_nome(shown, raw_name)
        if periodo is None:
            raise ValueError(
                "membro sem linhas e sem AAAAMM no nome do membro "
                "nem do bruto: partição não inferida"
            )
        ano, mes = periodo
    partitions = {"ano": ano, "mes": mes}
    moeda = pl.lit(moeda_for_date(ano, mes)).alias("simbolo_moeda")

    if verbete_cols:
        parsed = {v: _parse_verbete(v) for v in verbete_cols}
        lf_long = lf.unpivot(
            index=id_cols,
            on=verbete_cols,
            variable_name="verbete_col",
            value_name="valor",
        )
        lf_final = lf_long.with_columns(
            pl.col("verbete_col")
            .replace_strict(
                {k: v[0] for k, v in parsed.items()},
                return_dtype=pl.Utf8,
            )
            .alias("codigo_verbete"),
            pl.col("verbete_col")
            .replace_strict(
                {k: v[1] for k, v in parsed.items()},
                return_dtype=pl.Utf8,
            )
            .alias("nome_verbete"),
            moeda,
        ).drop("verbete_col")
    else:
        lf_final = lf.with_columns(
            pl.lit(None, dtype=pl.String).alias("codigo_verbete"),
            pl.lit(None, dtype=pl.String).alias("nome_verbete"),
            pl.lit(None, dtype=pl.String).alias("valor"),
            moeda,
        )
    return lf_final, partitions
