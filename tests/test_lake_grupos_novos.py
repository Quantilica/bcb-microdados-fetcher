"""Lake tipado de agências, meios de pagamento e SICOR: linhas, tipos e partição.

As linhas são recortes das respostas reais da fonte (coletadas em 2026-12-25), uma
por dataset, em ``fixtures/olinda/grupos_novos/<dataset>.json``.
"""

from __future__ import annotations

import datetime as dt
import decimal
import json
from pathlib import Path
from typing import Any

import polars as pl
import pyarrow.parquet as pq
import pytest
from quantilica.analytics.lake import check_dataset

from bcb_microdados_fetcher.constants import (
    AGENCIAS_DATASETS,
    MODO_RETRATO,
    OLINDA_ODATA_DATASETS,
    PAGAMENTOS_DATASETS,
    SICOR_DATASETS,
)
from bcb_microdados_fetcher.lake import contrato, converter
from bcb_microdados_fetcher.odata_sync import retrato_filename, serialize_rows

FIX = Path(__file__).parent / "fixtures" / "olinda" / "grupos_novos"
NOVOS = [d.dataset for d in (*AGENCIAS_DATASETS, *PAGAMENTOS_DATASETS, *SICOR_DATASETS)]
ANO = 2025


def _linhas(dataset: str) -> list[dict[str, Any]]:
    return json.loads((FIX / f"{dataset}.json").read_text(encoding="utf-8"))["value"]


def _nome(dataset: str) -> str:
    spec = OLINDA_ODATA_DATASETS[dataset]
    if spec.modo == MODO_RETRATO:  # o retrato leva a data da posição (23/12/2026)
        return retrato_filename(spec, dt.date(2026, 12, 23), dt.date(2026, 12, 25))
    base = dataset if spec.key is None else f"{dataset}_{ANO}"
    return f"{base}@20261225.json"


@pytest.fixture
def raw(tmp_path: Path) -> Path:
    raiz = tmp_path / "raw"
    for dataset in NOVOS:
        pasta = raiz / dataset
        pasta.mkdir(parents=True)
        spec = OLINDA_ODATA_DATASETS[dataset]
        (pasta / _nome(dataset)).write_bytes(serialize_rows(spec, _linhas(dataset)))
    return raiz


def _parquet(lake: Path, dataset: str) -> Path:
    (arquivo,) = (lake / "bcb-microdados" / dataset).rglob("*.parquet")
    return arquivo


def _converter(raw: Path, lake: Path, **kw: Any):
    return converter.convert(raw, lake, datasets=NOVOS, **kw)


def test_cada_dataset_tem_fixture_e_so_dados_do_ano() -> None:
    for dataset in NOVOS:
        linhas = _linhas(dataset)
        assert linhas, dataset
        spec = OLINDA_ODATA_DATASETS[dataset]
        if spec.key is not None:
            assert {str(r[spec.key])[:4] for r in linhas} == {str(ANO)}, dataset


def test_converte_os_16_datasets_com_a_contagem_de_linhas_do_bruto(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    res = _converter(raw, lake)
    assert res.errors == [] and res.converted == 16 and res.skipped == 0
    for dataset in NOVOS:
        spec = OLINDA_ODATA_DATASETS[dataset]
        arquivo = _parquet(lake, dataset)
        assert pq.read_metadata(arquivo).num_rows == len(_linhas(dataset)), dataset
        if spec.modo == MODO_RETRATO:  # ano e mês da posição (2026-12-23)
            assert {"ano=2026", "mes=12"} <= set(arquivo.parts), dataset
        else:
            assert ("ano=2025" in arquivo.parts) == (spec.key is not None), dataset
        assert not check_dataset(lake / "bcb-microdados" / dataset), dataset


def test_colunas_e_tipos_seguem_o_contrato_e_nenhuma_coluna_e_nula_de_tipo(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    _converter(raw, lake)
    for dataset in NOVOS:
        df = pl.read_parquet(_parquet(lake, dataset))
        esperado = [f.name for f in contrato(dataset).fields]
        assert df.columns == esperado, dataset
        assert pl.Null not in df.dtypes, dataset
        for campo in contrato(dataset).fields:
            tipo = df.schema[campo.name]
            if campo.tipo == "string":
                assert tipo == pl.String, (dataset, campo.name)
            elif campo.tipo == "date":
                assert tipo == pl.Date, (dataset, campo.name)
            elif campo.tipo.startswith("decimal"):
                assert isinstance(tipo, pl.Decimal), (dataset, campo.name)
            elif campo.tipo in ("int32", "int64"):
                assert tipo == getattr(pl, campo.tipo.capitalize()), (
                    dataset,
                    campo.name,
                )


def test_agencias_codigos_com_zeros_datas_e_nulos(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    _converter(raw, lake)
    df = pl.read_parquet(_parquet(lake, "agencias"))
    assert df["cnpj_basico"].str.len_chars().unique().to_list() == [8]
    assert df["cnpj_sequencial"].str.len_chars().unique().to_list() == [4]
    assert df["codigo_municipio_ibge"].str.len_chars().unique().to_list() == [7]
    assert df["data_posicao"].unique().to_list() == [dt.date(2026, 12, 23)]
    assert df["data_inicio_atividade"].dtype == pl.Date
    # texto vazio da fonte vira nulo; código de compensação ausente também
    assert df["numero_endereco"].null_count() == sum(
        1 for r in _linhas("agencias") if r["Numero"] == ""
    )
    assert df["codigo_compe"].null_count() == sum(
        1 for r in _linhas("agencias") if r["CodigoCompe"] is None
    )


def test_pagamentos_periodo_e_valores_exatos(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    _converter(raw, lake)
    mensal = pl.read_parquet(_parquet(lake, "pagamentos-meios-mensal"))
    assert mensal["competencia"].dtype == pl.Date
    assert all(d.day == 1 and d.year == ANO for d in mensal["competencia"])
    assert mensal["valor_pix"].dtype == pl.Decimal(20, 2)
    trimestral = pl.read_parquet(_parquet(lake, "pagamentos-meios-trimestral"))
    assert all(d.year == ANO for d in trimestral["data_fim_trimestre"])
    texto = pl.read_parquet(_parquet(lake, "pagamentos-cartoes-transacoes"))
    # a função devolve o trimestre como texto: o lake o guarda como inteiro
    assert texto["ano_trimestre"].dtype == pl.Int32
    assert set(texto["ano_trimestre"].to_list()) <= {ANO * 10 + t for t in (1, 2, 3, 4)}
    uf = pl.read_parquet(_parquet(lake, "pagamentos-estabelecimentos-uf"))
    assert uf["quantidade_estabelecimentos_captura_manual"].dtype == pl.Int64


def test_sicor_codigos_e_municipio_ibge(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    _converter(raw, lake)
    for dataset in ("sicor-custeio-municipio-produto", "sicor-municipio-finalidade"):
        df = pl.read_parquet(_parquet(lake, dataset))
        ibge = df["codigo_municipio_ibge"].drop_nulls()
        assert ibge.len() > 0 and ibge.str.len_chars().unique().to_list() == [7]
        assert df["ano_emissao"].unique().to_list() == [ANO]
        assert set(df["mes_emissao"].to_list()) <= set(range(1, 13))
    invest = pl.read_parquet(_parquet(lake, "sicor-investimento-municipio-produto"))
    assert "codigo_municipio_ibge" not in invest.columns  # só o código do BCB
    assert invest["codigo_municipio_bcb"].str.len_chars().min() >= 4
    assert invest["valor_investimento"].dtype == pl.Decimal(20, 2)
    assert isinstance(invest["valor_investimento"][0], decimal.Decimal)


def test_segunda_conversao_pula_tudo_e_uma_versao_nova_reconverte(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    _converter(raw, lake)
    de_novo = _converter(raw, lake)
    assert de_novo.converted == 0 and de_novo.skipped == 16 and de_novo.errors == []
    # uma posição nova é outro arquivo do bruto e outro Parquet; o de antes não muda
    spec = OLINDA_ODATA_DATASETS["agencias"]
    linhas = _linhas("agencias")
    antes = _parquet(lake, "agencias")
    mtime = antes.stat().st_mtime_ns
    dia = [{**r, "Posicao": "24/12/2026"} for r in linhas]
    nome = retrato_filename(spec, dt.date(2026, 12, 24), dt.date(2026, 12, 26))
    (raw / "agencias" / nome).write_bytes(serialize_rows(spec, dia))
    depois = _converter(raw, lake)
    assert depois.converted == 1 and depois.skipped == 16 and depois.errors == []
    assert antes.stat().st_mtime_ns == mtime
    assert len(list((lake / "bcb-microdados" / "agencias").rglob("*.parquet"))) == 2


def test_valor_que_nao_e_numero_derruba_so_o_arquivo_com_a_coluna(
    raw: Path, tmp_path: Path
) -> None:
    spec = OLINDA_ODATA_DATASETS["pagamentos-terminais-pos-uf"]
    linhas = _linhas("pagamentos-terminais-pos-uf")
    linhas[0] = {**linhas[0], "qtdTermPOS": "muitos"}
    (raw / spec.dataset / _nome(spec.dataset)).write_bytes(serialize_rows(spec, linhas))
    res = _converter(raw, tmp_path / "lake")
    assert res.converted == 15
    (erro,) = res.errors
    assert "pagamentos-terminais-pos-uf" in erro and "quantidade_terminais_pos" in erro


def test_coluna_nova_da_fonte_falha_o_arquivo(raw: Path, tmp_path: Path) -> None:
    spec = OLINDA_ODATA_DATASETS["sicor-custeio-municipio-produto"]
    linhas = [{**r, "colunaNova": 1} for r in _linhas(spec.dataset)]
    (raw / spec.dataset / _nome(spec.dataset)).write_bytes(serialize_rows(spec, linhas))
    res = _converter(raw, tmp_path / "lake")
    assert res.converted == 15 and len(res.errors) == 1
    assert "colunaNova" in res.errors[0]


def test_inventario_declara_cada_bruto_com_o_dataset_dele(raw: Path) -> None:
    planejados = converter.inventory(raw)
    por_dataset = {p.dataset for p in planejados if p.skip_reason is None}
    assert set(NOVOS) <= por_dataset
