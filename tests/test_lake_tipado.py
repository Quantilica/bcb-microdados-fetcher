"""Testes do Parquet tipado do lake do BCB (contratos de colunas empacotados)."""

from __future__ import annotations

import datetime as dt
import json
import zipfile
from decimal import Decimal
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")
pytest.importorskip("duckdb")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.schema import DataContract  # noqa: E402

from bcb_microdados_fetcher.lake import SOURCE_ID, contrato, converter  # noqa: E402

DATASETS = converter.datasets()
# Contratos que subiram de versão; os demais seguem em 2. Os 16 datasets de agências,
# meios de pagamento e SICOR nasceram tipados, na versão 1.
VERSAO_DO_CONTRATO = {
    "scr-sub-regiao": 3,
    "agencias": 1,
    **dict.fromkeys(
        (d for d in DATASETS if d.startswith(("pagamentos-", "sicor-"))),
        1,
    ),
}
FIX = Path(__file__).parent / "fixtures" / "olinda"

# --- contratos empacotados -----------------------------------------------------------


def test_todo_dataset_tem_contrato_empacotado_e_nenhum_e_orfao() -> None:
    pasta = resources.files("bcb_microdados_fetcher") / "contratos"
    nomes = {
        item.name.removesuffix(".columns.toml")
        for item in pasta.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert nomes == set(DATASETS)
    assert len(DATASETS) == 23 + 16


def test_contrato_ausente_e_erro() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset", DATASETS)
def test_contrato_do_dataset(dataset: str) -> None:
    c = contrato(dataset)

    assert isinstance(c, DataContract) and contrato(dataset) is c  # em cache
    assert (c.dataset_id, c.version, c.conformado) == (
        dataset,
        VERSAO_DO_CONTRATO.get(dataset, 2),
        True,
    )
    assert c.colunas_extras == "erro" and c.max_invalid_frac == 0.0
    c.check_definition()
    assert DataContract.from_toml(c.to_toml()).sha256() == c.sha256()
    chaves = [f.name for f in c.fields if f.chave_cruzamento]
    assert chaves, "o contrato diz quais colunas servem para cruzar"
    for f in c.fields:
        assert nome_conforma(f.name), f.name
        assert f.description and f.description.rstrip().endswith("."), f.name
        assert f.nome_na_fonte, f.name
        if f.tipo in ("float64",) or str(f.tipo).startswith("decimal"):
            assert f.separador_decimal in (",", "."), f.name
        if f.unidade is None and f.name.startswith("valor_"):
            pytest.fail(f"{f.name}: valor sem unidade")
        # prefixos semânticos da norma
        if f.name.startswith("data_") and not f.name.startswith("data_hora_"):
            assert f.tipo == "date", f.name
        if f.name.startswith("valor_") or f.name == "valor":
            assert str(f.tipo).startswith("decimal"), f.name
        if f.name.startswith("quantidade_"):
            assert f.tipo in ("int32", "int64"), f.name
        if f.name.startswith(("codigo_", "cnpj", "nome_", "sigla_")):
            assert f.tipo == "string", f.name


def test_valores_monetarios_sao_decimais_e_as_taxas_sao_percentuais_float() -> None:
    for dataset in DATASETS:
        for f in contrato(dataset).fields:
            if f.name.startswith("valor_"):
                assert f.tipo.startswith("decimal("), (dataset, f.name)
            if f.name.startswith("percentual_"):
                assert f.tipo == "float64", (dataset, f.name)
    assert {f.tipo for f in contrato("estban-agencia").fields if f.name == "valor"} == {
        "decimal(20,0)"
    }


# --- SCR -----------------------------------------------------------------------------

SCR_ESPERADO = {
    "data_base": "date32[day]",
    "sigla_uf": "string",
    "segmento_instituicao": "string",
    "tipo_cliente": "string",
    "cnae_ocupacao": "string",
    "porte": "string",
    "modalidade": "string",
    "submodalidade": "string",
    "origem_recursos": "string",
    "indexador": "string",
    "quantidade_operacoes": "int32",
    "em_sigilo": "bool",
    **{
        f"valor_{n}": "decimal128(18, 2)"
        for n in (
            "a_vencer_ate_90_dias",
            "a_vencer_de_91_ate_360_dias",
            "a_vencer_de_361_ate_1080_dias",
            "a_vencer_de_1081_ate_1800_dias",
            "a_vencer_de_1801_ate_5400_dias",
            "a_vencer_acima_de_5400_dias",
            "carteira_a_vencer",
            "vencido_de_15_ate_90_dias",
            "vencido_acima_de_90_dias",
            "carteira_vencida",
            "carteira_ativa",
            "carteira_inadimplencia",
            "ativo_problematico",
        )
    },
}
SCR_CABECALHO = (
    "data_base;uf;segmento;cliente;cnae_ocupacao;porte;modalidade;submodalidade;"
    "origem;indexador;numero_de_operacoes;a_vencer_ate_90_dias;"
    "a_vencer_de_91_ate_360_dias;a_vencer_de_361_ate_1080_dias;"
    "a_vencer_de_1081_ate_1800_dias;a_vencer_de_1801_ate_5400_dias;"
    "a_vencer_acima_de_5400_dias;carteira_a_vencer;vencido_de_15_ate_90_dias;"
    "vencido_acima_de_90_dias;carteira_vencida;carteira_ativa;"
    "carteira_inadimplencia;ativo_problematico\n"
)


def _scr_linha(operacoes: str = "12", valor: str = "1500,50") -> str:
    meta = (
        "2024-01-31;SP;Banco;PF;Aposentado/pensionista;Médio;Cartão;Rotativo;"
        "Sem destinação específica;Prefixado"
    )
    return ";".join([meta, operacoes, *[valor] * 13]) + "\n"


def _scr(tmp_path: Path, corpo: str, cabecalho: str = SCR_CABECALHO):
    raw, lake = tmp_path / "raw" / "scr", tmp_path / "lake"
    raw.mkdir(parents=True)
    with zipfile.ZipFile(raw / "scr_2024@20261101.zip", "w") as zf:
        zf.writestr("scrdata_202401.csv", (cabecalho + corpo).encode("utf-8-sig"))
    return converter.convert(raw.parent, lake), lake


def _um_parquet(lake: Path, dataset: str) -> Path:
    [parquet] = sorted((lake / SOURCE_ID / dataset).rglob("*.parquet"))
    return parquet


def _schema(parquet: Path) -> dict[str, str]:
    return {f.name: str(f.type) for f in pq.read_schema(parquet)}


def _confere_tipos_sem_large_string(parquet: Path) -> None:
    for f in pq.read_schema(parquet):
        assert not pa.types.is_large_string(f.type), f.name
        assert not pa.types.is_null(f.type), f.name
        esperado = tipos_logicos_esperados(f.name)
        if esperado is not None:
            assert tipo_logico_de_arrow(str(f.type)) in esperado, f.name


def test_scr_nomes_tipos_e_rodape(tmp_path: Path) -> None:
    res, lake = _scr(tmp_path, _scr_linha())

    assert (res.converted, res.errors, res.warnings) == (1, [], [])
    parquet = _um_parquet(lake, "scr")
    esquema = {k: v for k, v in _schema(parquet).items() if k not in ("ano", "mes")}
    assert esquema == SCR_ESPERADO
    assert list(esquema) == [f.name for f in contrato("scr").fields]
    _confere_tipos_sem_large_string(parquet)
    assert check_dataset(lake / SOURCE_ID / "scr") == []
    rodape = pq.read_metadata(parquet).metadata
    assert rodape[b"quantilica.schema_version"] == b"2"
    assert rodape[b"quantilica.contract.id"] == b"scr"
    assert rodape[b"quantilica.contract.sha256"].decode() == contrato("scr").sha256()
    assert json.loads(rodape.get(b"quantilica.cast_nulls", b"{}")) == {}
    descritor = json.loads((lake / SOURCE_ID / "scr" / "_dataset.json").read_text())
    assert descritor["schema_version"] == 2


def test_scr_sigilo_vira_nulo_com_a_marca_e_decimal_e_exato(tmp_path: Path) -> None:
    corpo = _scr_linha("-1", "0,10") + _scr_linha("7", "1234567890,01")
    _, lake = _scr(tmp_path, corpo)

    a, b = pq.read_table(_um_parquet(lake, "scr")).to_pylist()
    assert (a["quantidade_operacoes"], a["em_sigilo"]) == (None, True)
    assert (b["quantidade_operacoes"], b["em_sigilo"]) == (7, False)
    assert a["data_base"] == dt.date(2024, 1, 31)
    assert a["valor_carteira_ativa"] == Decimal("0.10")
    assert b["valor_carteira_ativa"] == Decimal("1234567890.01")
    assert a["porte"] == "Médio"


def test_scr_valor_que_nao_e_numero_falha_o_mes_com_a_coluna_e_o_exemplo(
    tmp_path: Path,
) -> None:
    linha = _scr_linha().rsplit(";", 3)
    ruim = ";".join([linha[0], "12x,00", *linha[2:]])  # valor_carteira_ativa
    res, lake = _scr(tmp_path, ruim)

    assert res.converted == 0
    [erro] = res.errors
    assert "valor_carteira_ativa" in erro and "12x,00" in erro
    assert list(lake.rglob("*.parquet")) == []


def test_scr_coluna_fora_do_contrato_falha(tmp_path: Path) -> None:
    res, _ = _scr(tmp_path, "2024-01-31;SP;x\n", "data_base;uf;coluna_nova\n")

    assert res.converted == 0
    assert "coluna_nova" in res.errors[0]


def test_scr_decimal_com_tres_casas_nao_e_arredondado(tmp_path: Path) -> None:
    res, _ = _scr(tmp_path, _scr_linha(valor="10,125"))

    assert res.converted == 0 and "valor_" in res.errors[0]


def test_segunda_execucao_pula_e_contrato_editado_reconverte(tmp_path: Path) -> None:
    res, lake = _scr(tmp_path, _scr_linha())
    assert res.converted == 1
    assert converter.convert(tmp_path / "raw", lake).skipped == 1


# --- ESTBAN --------------------------------------------------------------------------

ESTBAN_COMUM = {
    "competencia": "date32[day]",
    "sigla_uf": "string",
    "codigo_municipio_bcb": "string",
    "nome_municipio": "string",
    "cnpj_basico": "string",
}


def _estban(tmp_path: Path, dataset: str, csv: str):
    raw, lake = tmp_path / "raw" / dataset, tmp_path / "lake"
    raw.mkdir(parents=True)
    membro = (
        "202406_ESTBAN_AG.csv" if dataset.endswith("agencia") else "202406_ESTBAN.csv"
    )
    with zipfile.ZipFile(raw / f"{dataset}_2024-06@20261101.zip", "w") as zf:
        zf.writestr(membro, csv.encode("latin-1"))
    return converter.convert(raw.parent, lake), lake


def test_estban_municipio_nomes_tipos_e_valores(tmp_path: Path) -> None:
    csv = (
        "ESTBAN (Documento 4500) por municipio\nData de geracao dos dados: x\n"
        "#DATA_BASE;UF;CODMUN;MUNICIPIO;CNPJ;NOME_INSTITUICAO;AGEN_ESPERADAS;"
        "AGEN_PROCESSADAS;CODMUN_IBGE;VERBETE_110_DISPONIBILIDADES;"
        "VERBETE_160_OPERACOES_DE_CREDITO\n"
        "202406;SP;7388;SAO PAULO   ;00000000;BANCO DO BRASIL;12;11;3550308;-50000;\n"
        "202406;;;;00000001;BANCO SEM MUNICIPIO;1;1;;7;9\n"
    )
    res, lake = _estban(tmp_path, "estban-municipio", csv)

    assert (res.converted, res.errors) == (1, [])
    parquet = _um_parquet(lake, "estban-municipio")
    esquema = {k: v for k, v in _schema(parquet).items() if k not in ("ano", "mes")}
    assert esquema == {
        **ESTBAN_COMUM,
        "nome_instituicao": "string",
        "quantidade_agencias_esperadas": "int32",
        "quantidade_agencias_processadas": "int32",
        "codigo_municipio_ibge": "string",
        "codigo_verbete": "string",
        "nome_verbete": "string",
        "valor": "decimal128(20, 0)",
        "simbolo_moeda": "string",
    }
    _confere_tipos_sem_large_string(parquet)
    linhas = {
        (r["cnpj_basico"], r["codigo_verbete"]): r
        for r in pq.read_table(parquet).to_pylist()
    }
    assert len(linhas) == 4
    primeira = linhas["00000000", "110"]
    assert primeira["valor"] == Decimal(-50000)
    assert primeira["nome_municipio"] == "SAO PAULO"
    assert primeira["codigo_municipio_ibge"] == "3550308"
    assert linhas["00000000", "160"]["valor"] is None  # campo em branco da fonte
    sem_municipio = linhas["00000001", "110"]
    assert sem_municipio["sigla_uf"] is None
    assert sem_municipio["codigo_municipio_ibge"] is None
    assert sem_municipio["valor"] == Decimal(7)
    assert check_dataset(lake / SOURCE_ID / "estban-municipio") == []


def test_estban_agencia_cnpj_da_agencia_sem_apostrofo(tmp_path: Path) -> None:
    csv = (
        "ESTBAN (Documento 4500) por agencia\nData de geracao dos dados: x\n"
        "#DATA_BASE;UF;CODMUN;MUNICIPIO;CNPJ;NOME_INSTITUICAO;AGENCIA;CODMUN_IBGE;"
        "VERBETE_110_DISPONIBILIDADES\n"
        "202406;SP;7388;SAO PAULO;00000000;BANCO DO BRASIL;'00000000517569;3550308;5\n"
    )
    res, lake = _estban(tmp_path, "estban-agencia", csv)

    assert (res.converted, res.errors) == (1, [])
    [linha] = pq.read_table(_um_parquet(lake, "estban-agencia")).to_pylist()
    assert linha["cnpj_agencia"] == "00000000517569"
    assert linha["cnpj_basico"] == "00000000"
    assert linha["simbolo_moeda"] == "R$"
    assert linha["competencia"] == dt.date(2024, 6, 1)


def test_estban_valor_que_nao_e_inteiro_falha(tmp_path: Path) -> None:
    csv = (
        "ESTBAN\nx\n#DATA_BASE;UF;CODMUN;MUNICIPIO;CNPJ;NOME_INSTITUICAO;AGENCIA;"
        "CODMUN_IBGE;VERBETE_110_DISPONIBILIDADES\n"
        "202406;SP;1;S;00000000;B;'00000000517569;3550308;12,5\n"
    )
    res, _ = _estban(tmp_path, "estban-agencia", csv)

    assert res.converted == 0 and "valor" in res.errors[0] and "12,5" in res.errors[0]


# --- COSIF ---------------------------------------------------------------------------


def _cosif(tmp_path: Path, membros: dict[str, str], nome: str = "bancos_2024-12"):
    raw, lake = tmp_path / "raw" / "cosif", tmp_path / "lake"
    raw.mkdir(parents=True)
    with zipfile.ZipFile(raw / f"cosif_{nome}@20261101.zip", "w") as zf:
        for membro, csv in membros.items():
            zf.writestr(membro, csv.encode("cp1252"))
    return converter.convert(raw.parent, lake), lake


L11 = (
    "Balancete\nx\ny\n#DATA_BASE;DOCUMENTO;CNPJ;AGENCIA;NOME_INSTITUICAO;COD_CONGL;"
    "NOME_CONGL;TAXONOMIA;CONTA;NOME_CONTA;SALDO\n"
)
L11_3M = (
    "Balancete\nx\ny\n#DATA_BASE;DOCUMENTO;CNPJ;AGENCIA;NOME_INSTITUICAO;COD_CONGL;"
    "NOME_CONGL;TAXONOMIA;CONTA;NOME_CONTA;SALDO;REALIZAVEL ATE 3M;REALIZAVEL APOS 3M\n"
)


def test_cosif_tipos_e_leiautes_no_mesmo_mes(tmp_path: Path) -> None:
    membros = {
        "202412BANCOS_A.csv": L11
        + "202412;4010;00000000;;BANCO;;;BANCOS MULTIPLOS;11112222;CAIXA;1234,50\n",
        "202412BANCOS_B.csv": L11_3M
        + "202412;4010;00000001;;BANCO B;C0000001;GRUPO;BANCOS;11112223;CAIXA;"
        "-0,01;1,00;2,00\n",
    }
    res, lake = _cosif(tmp_path, membros)

    assert (res.converted, res.errors) == (2, [])
    parquet = _um_parquet(lake, "cosif")
    assert parquet.name == "cosif_bancos_202412.parquet"
    esquema = {
        k: v
        for k, v in _schema(parquet).items()
        if k not in ("segmento", "ano", "mes", "_origem")
    }
    assert esquema == {
        "competencia": "date32[day]",
        "codigo_documento": "string",
        "cnpj_basico": "string",
        "codigo_agencia": "string",
        "nome_instituicao": "string",
        "codigo_conglomerado": "string",
        "nome_conglomerado": "string",
        "taxonomia": "string",
        "atributo": "string",
        "codigo_conta": "string",
        "nome_conta": "string",
        "valor_saldo": "decimal128(20, 2)",
        "valor_realizavel_ate_3_meses": "decimal128(20, 2)",
        "valor_realizavel_apos_3_meses": "decimal128(20, 2)",
        "simbolo_moeda": "string",
        "plano_contas": "string",
    }
    a, b = sorted(pq.read_table(parquet).to_pylist(), key=lambda r: r["cnpj_basico"])
    assert a["valor_saldo"] == Decimal("1234.50")
    assert a["valor_realizavel_ate_3_meses"] is None  # o leiaute A não traz a coluna
    assert b["valor_saldo"] == Decimal("-0.01")
    assert b["valor_realizavel_ate_3_meses"] == Decimal("1.00")
    assert b["valor_realizavel_apos_3_meses"] == Decimal("2.00")
    assert a["codigo_conglomerado"] is None and b["codigo_conglomerado"] == "C0000001"
    assert a["codigo_documento"] == "4010"
    assert check_dataset(lake / SOURCE_ID / "cosif") == []
    rodape = pq.read_metadata(parquet).metadata
    assert rodape[b"quantilica.schema_version"] == b"2"
    assert rodape[b"quantilica.contract.sha256"].decode() == contrato("cosif").sha256()


def test_cosif_saldo_com_lixo_falha_o_grupo_com_a_coluna(tmp_path: Path) -> None:
    membros = {
        "202412BANCOS.csv": L11
        + "202412;4010;00000000;;BANCO;;;T;11112222;CAIXA;12a4,50\n"
    }
    res, lake = _cosif(tmp_path, membros)

    assert res.converted == 0
    assert "valor_saldo" in res.errors[0] and "12a4,50" in res.errors[0]
    assert list(lake.rglob("*.parquet")) == []


def test_cosif_coluna_nova_da_fonte_falha(tmp_path: Path) -> None:
    csv = (
        "Balancete\nx\ny\n#DATA_BASE;DOCUMENTO;CNPJ;CONTA;SALDO;NOVIDADE\n"
        "202412;4010;00000000;1;1,00;x\n"
    )
    res, _ = _cosif(tmp_path, {"202412BANCOS.csv": csv})

    assert res.converted == 0 and "novidade" in res.errors[0]


# --- Olinda (JSON) -------------------------------------------------------------------


def _olinda_json(tmp_path: Path, pasta: str, nome: str, linhas: list[dict]):
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    (raw / pasta).mkdir(parents=True)
    (raw / pasta / nome).write_text(json.dumps({"value": linhas}), encoding="utf-8")
    return converter.convert(raw, lake), lake


FOCUS = {
    "Indicador": "IPCA",
    "Data": "2026-01-02",
    "DataReferencia": "01/2026",
    "Media": 0.5,
    "Mediana": 0.4,
    "DesvioPadrao": 0.1,
    "Minimo": 0.2,
    "Maximo": 0.9,
    "numeroRespondentes": 42,
    "baseCalculo": 1,
}


def test_focus_mensal_tipos_e_competencia_projetada(tmp_path: Path) -> None:
    res, lake = _olinda_json(
        tmp_path,
        "expectativas-mensais",
        "expectativas-mensais_2026@20261209.json",
        [FOCUS, {**FOCUS, "numeroRespondentes": None, "DataReferencia": "02/2026"}],
    )

    assert (res.converted, res.errors) == (1, [])
    parquet = _um_parquet(lake, "expectativas-mensais")
    assert {k: v for k, v in _schema(parquet).items() if k != "ano"} == {
        "indicador": "string",
        "data_expectativa": "date32[day]",
        "competencia_projetada": "date32[day]",
        "media": "double",
        "mediana": "double",
        "desvio_padrao": "double",
        "minimo": "double",
        "maximo": "double",
        "quantidade_respondentes": "int32",
        "codigo_base_calculo": "string",
    }
    a, b = pq.read_table(parquet).to_pylist()
    assert a["competencia_projetada"] == dt.date(2026, 1, 1)
    assert b["competencia_projetada"] == dt.date(2026, 2, 1)
    assert (a["quantidade_respondentes"], b["quantidade_respondentes"]) == (42, None)
    assert a["codigo_base_calculo"] == "1"
    assert check_dataset(lake / SOURCE_ID / "expectativas-mensais") == []


def test_focus_cabecalho_em_minusculas_casa_com_o_contrato(tmp_path: Path) -> None:
    linha = {
        "indicador": "Selic",
        "Data": "2026-01-02",
        "reuniao": "R1/2026",
        "tipoCalculo": "L",
        "media": 15.0,
        "mediana": 15.0,
        "desvioPadrao": 0.0,
        "coeficienteVariacao": 0.0,
        "minimo": 15.0,
        "maximo": 15.0,
    }
    res, lake = _olinda_json(
        tmp_path,
        "expectativas-top5-selic",
        "expectativas-top5-selic_2026@20261209.json",
        [linha],
    )

    assert (res.converted, res.errors) == (1, [])
    [r] = pq.read_table(_um_parquet(lake, "expectativas-top5-selic")).to_pylist()
    assert r["coeficiente_variacao"] == 0.0 and r["tipo_calculo"] == "L"


def test_focus_suavizada_e_booleana_e_valor_fora_do_dominio_falha(
    tmp_path: Path,
) -> None:
    linha = {
        "Indicador": "IPCA",
        "Data": "2026-01-02",
        "Suavizada": "S",
        "Media": 3.9,
        "Mediana": 3.9,
        "DesvioPadrao": 0.3,
        "Minimo": 3.2,
        "Maximo": 5.1,
        "numeroRespondentes": 139,
        "baseCalculo": 0,
    }
    res, lake = _olinda_json(
        tmp_path,
        "expectativas-inflacao-12-meses",
        "expectativas-inflacao-12-meses_2026@20261209.json",
        [linha, {**linha, "Suavizada": "N"}],
    )
    assert res.errors == []
    a, b = pq.read_table(
        _um_parquet(lake, "expectativas-inflacao-12-meses")
    ).to_pylist()
    assert (a["suavizada"], b["suavizada"]) == (True, False)

    res2, _ = _olinda_json(
        tmp_path / "ruim",
        "expectativas-inflacao-12-meses",
        "expectativas-inflacao-12-meses_2026@20261209.json",
        [{**linha, "Suavizada": "Talvez"}],
    )
    assert res2.converted == 0 and "suavizada" in res2.errors[0]


def test_juros_mensal_mes_por_extenso_e_competencia(tmp_path: Path) -> None:
    linha = {
        "Mes": "Jan-2026",
        "Modalidade": "Cheque especial - Prefixado",
        "Posicao": 3,
        "InstituicaoFinanceira": "BANCO X",
        "TaxaJurosAoMes": 1.48,
        "TaxaJurosAoAno": 19.26,
        "cnpj8": "00655522",
        "anoMes": "2026-01",
    }
    res, lake = _olinda_json(
        tmp_path, "juros-mensal", "juros-mensal_2026@20261209.json", [linha]
    )

    assert (res.converted, res.errors) == (1, [])
    [r] = pq.read_table(_um_parquet(lake, "juros-mensal")).to_pylist()
    assert r["data_mes"] == dt.date(2026, 1, 1) == r["competencia"]
    assert r["cnpj_basico"] == "00655522"  # zeros à esquerda preservados
    assert r["percentual_juros_ao_mes"] == pytest.approx(1.48)
    assert r["posicao"] == 3


def test_pix_codigos_e_valores(tmp_path: Path) -> None:
    linhas = json.loads((FIX / "pix_municipio_202509.json").read_text())["value"]
    res, lake = _olinda_json(
        tmp_path,
        "pix-municipio-transacoes",
        "pix-municipio-transacoes_2025-09.json",
        linhas,
    )

    assert (res.converted, res.errors) == (1, [])
    parquet = _um_parquet(lake, "pix-municipio-transacoes")
    _confere_tipos_sem_large_string(parquet)
    esquema = _schema(parquet)
    assert esquema["codigo_municipio_ibge"] == "string"
    assert esquema["valor_pagador_pf"] == "decimal128(20, 2)"
    assert esquema["quantidade_pagador_pf"] == "int64"
    assert esquema["quantidade_pessoas_pagador_pf"] == "int32"
    rodape = pq.read_metadata(parquet).metadata
    assert json.loads(rodape.get(b"quantilica.cast_nulls", b"{}")) == {}


def test_olinda_valor_monetario_com_tres_casas_falha(tmp_path: Path) -> None:
    linhas = json.loads((FIX / "pix_municipio_202509.json").read_text())["value"]
    linhas[0]["VL_PagadorPF"] = 10.123
    res, _ = _olinda_json(
        tmp_path,
        "pix-municipio-transacoes",
        "pix-municipio-transacoes_2025-09.json",
        linhas,
    )

    assert res.converted == 0 and "valor_pagador_pf" in res.errors[0]


def test_olinda_coluna_nova_da_fonte_falha(tmp_path: Path) -> None:
    res, _ = _olinda_json(
        tmp_path,
        "juros-parametros-consulta",
        "juros-parametros-consulta@20261209.json",
        [
            {
                "codigoSegmento": "1",
                "segmento": "Pessoa Física",
                "codigoModalidade": "1205101",
                "modalidade": "x",
                "tipoModalidade": "D",
                "campoNovo": 1,
            }
        ],
    )

    assert res.converted == 0 and "campoNovo" in res.errors[0]


def test_sub_regiao_risco_nulo_de_2025_tem_o_tipo_do_contrato(tmp_path: Path) -> None:
    linhas = json.loads((FIX / "scr_sub_regiao_202609.json").read_text())["value"]
    for r in linhas:
        r["RISCO"] = None
    res, lake = _olinda_json(
        tmp_path, "scr-sub-regiao", "scr-sub-regiao_2026-09.json", linhas
    )

    assert (res.converted, res.errors) == (1, [])
    parquet = _um_parquet(lake, "scr-sub-regiao")
    assert _schema(parquet)["risco"] == "string"  # nunca o tipo null
    assert {r["risco"] for r in pq.read_table(parquet).to_pylist()} == {None}
