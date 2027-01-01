"""Leitura dos JSON do Olinda (mensais, por ano e retratos).

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

import polars as pl
from quantilica.analytics.lake_nomes import chave_de_casamento
from quantilica.core.lake import file_key

from bcb_microdados_fetcher.constants import (
    OLINDA_ODATA_DATASETS,
    PIX_DATASET,
    OlindaDataset,
)
from bcb_microdados_fetcher.lake_comum import _extract_year_month
from bcb_microdados_fetcher.odata_sync import read_rows

#: o JSON de um mês sem linhas tem menos de 200 bytes; acima disto o arquivo tem dados
_OLINDA_VAZIO_MAX = 4096


def _olinda_vazio(path: Path) -> bool:
    """True se o JSON é ``{"value": []}``: o BCB ainda não publicou o mês.

    JSON ilegível não é mês vazio: quem converte o lê de novo e relata o erro.
    """
    if Path(path).stat().st_size > _OLINDA_VAZIO_MAX:
        return False
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except ValueError:
        return False
    return isinstance(payload, dict) and payload.get("value") == []


def _read_olinda(path: Path, dataset: str) -> tuple[pl.DataFrame, dict[str, int]]:
    """Lê o JSON ``{"value": [...]}`` de uma função OData do Olinda.

    Os valores entram com o tipo do JSON (número, texto); o contrato do dataset dá o
    nome e o tipo final. Os códigos IBGE do Pix, que a fonte publica como número, vão
    para texto com os zeros à esquerda (7 dígitos do município, 2 da UF). A partição
    ``ano``/``mes`` vem do próprio dado (``AnoMes``/``DATA_BASE``), precisa ser única
    no arquivo e sai das colunas: ela vive na pasta.

    Raises:
        ValueError: JSON sem ``value``, vazio, ou com mais de um mês.
    """
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("JSON do Olinda sem linhas em 'value'")
    df = pl.DataFrame(rows, infer_schema_length=None)
    if dataset == PIX_DATASET:
        period_col = "AnoMes"
        df = df.with_columns(
            pl.col("Municipio_Ibge").cast(pl.String).str.zfill(7),
            pl.col("Estado_Ibge").cast(pl.String).str.zfill(2),
        )
    else:
        period_col = "DATA_BASE"
    periods = df[period_col].unique().to_list()
    if len(periods) != 1:
        raise ValueError(f"arquivo com {len(periods)} períodos em {period_col}")
    ano, mes = _extract_year_month(periods[0])
    return df.drop(period_col), {"ano": ano, "mes": mes}


def _alias(dataset_id: str) -> str:
    """O ``alias`` do ``_dataset.json``: o id com ``-`` trocado por ``_``."""
    return dataset_id.replace("-", "_")


def _odata_do_arquivo(raw_file: Path) -> tuple[OlindaDataset, int | None] | None:
    """O conjunto e o ano de um bruto do Focus ou das taxas de juros.

    O conjunto vem da pasta do arquivo (o nome do dataset); o ano, do nome
    ``<dataset>_<AAAA>@<carimbo>.json`` (conjunto com data) ou, na dimensão,
    ``<dataset>@<carimbo>.json``. ``None`` para o que não é nenhum dos dois.
    """
    spec = OLINDA_ODATA_DATASETS.get(raw_file.parent.name)
    if spec is None or raw_file.suffix != ".json":
        return None
    chave = file_key(raw_file)
    if spec.key is None:
        return (spec, None) if chave == spec.dataset else None
    m = re.fullmatch(rf"{re.escape(spec.dataset)}_(\d{{4}})", chave)
    return (spec, int(m[1])) if m else None


def _read_retrato(path: Path, spec: OlindaDataset, posicao: dt.date) -> pl.DataFrame:
    """Lê o JSON de um retrato, sem tirar coluna: ``Posicao`` vira ``data_posicao``.

    Raises:
        ValueError: sem linhas, ou com linha de posição diferente da do nome.
    """
    rows = read_rows(path)
    if not rows:
        raise ValueError("JSON do Olinda sem linhas em 'value'")
    df = pl.DataFrame(rows, infer_schema_length=None)
    campo = spec.posicao or ""
    if campo not in df.columns:
        raise ValueError(f"{path.name}: sem a coluna da posição {campo!r}")
    valores = df[campo].cast(pl.String).unique().to_list()
    esperado = posicao.strftime("%d/%m/%Y")
    if valores != [esperado]:
        raise ValueError(
            f"{path.name}: posição {sorted(map(str, valores))} em arquivo de {esperado}"
        )
    return df


def _ano_da_chave(valor: Any) -> int:
    """Ano de uma chave ``AAAA-MM-DD`` ou ``AAAA-MM`` (texto) ou de uma data."""
    return int(valor[:4]) if isinstance(valor, str) else int(valor.year)


def _read_odata(
    path: Path, spec: OlindaDataset, ano: int | None
) -> tuple[pl.DataFrame, dict[str, int]]:
    """Lê o JSON de um conjunto OData, sem tirar nem alterar nenhuma coluna.

    Os valores entram com o tipo do JSON; o contrato do dataset dá o nome (a fonte
    escreve ``baseCalculo`` e ``basecalculo`` conforme o ano; o casamento ignora a
    caixa) e o tipo final. A partição ``ano`` vem do nome do arquivo e precisa ser a
    de todas as linhas.

    Raises:
        ValueError: sem linhas, ou com linha fora do ano do arquivo.
    """
    rows = read_rows(path)
    if not rows:
        raise ValueError("JSON do Olinda sem linhas em 'value'")
    df = pl.DataFrame(rows, infer_schema_length=None)
    if ano is None:
        return df, {}
    assert spec.key is not None
    chave = next(
        (
            c
            for c in df.columns
            if chave_de_casamento(c) == chave_de_casamento(spec.key)
        ),
        None,
    )
    if chave is None:
        raise ValueError(f"{path.name}: sem a coluna de data {spec.key!r}")
    anos = df[chave].cast(pl.String).str.slice(0, 4).unique()
    if anos.len() != 1 or int(anos[0]) != ano:
        raise ValueError(
            f"{path.name}: linhas de {sorted(anos.cast(pl.String).to_list())} "
            f"em arquivo de {ano}"
        )
    return df, {"ano": ano}
