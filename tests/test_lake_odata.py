"""Lake dos conjuntos OData do Olinda (Focus e juros): fidelidade, skip, inventário."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import polars as pl
import pytest
from quantilica.analytics.lake import check_dataset
from quantilica.analytics.lake_nomes import chave_de_casamento
from quantilica.core.lake import Planned

from bcb_microdados_fetcher.client import olinda_page_fetcher
from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS as DATASETS
from bcb_microdados_fetcher.lake import (
    DATASETS as TODOS,
)
from bcb_microdados_fetcher.lake import (
    ODATA_DATASETS,
    contrato,
    converter,
)
from bcb_microdados_fetcher.odata_sync import (
    latest_version,
    serialize_rows,
    sync_olinda_entry,
)

from .olinda_fake import FakeOlinda, cliente

FIX = Path(__file__).parent / "fixtures" / "olinda"

#: dataset -> fixture gravada da fonte, e o ano das linhas
FONTES = {
    "expectativas-selic": ("focus_selic_2026.json", 2026),
    "expectativas-top5-selic": ("focus_top5_selic_2026.json", 2026),
    "expectativas-mensais": ("focus_mensais_2026.json", 2026),
    "expectativas-anuais": ("focus_anuais_2026.json", 2026),
    "expectativas-datas-referencia": ("focus_datas_referencia.json", None),
    "juros-diaria": ("juros-diaria_2026.json", 2026),
    "juros-mensal": ("juros-mensal_2026.json", 2026),
    "juros-parametros-consulta": ("juros-parametros-consulta.json", None),
    "juros-consulta-datas": ("juros-consulta-datas.json", None),
}


def _linhas(nome: str) -> list[dict[str, Any]]:
    return json.loads((FIX / nome).read_text(encoding="utf-8"))["value"]


CARIMBO = "20261207"


def _nome(dataset: str, ano: int | None, carimbo: str = CARIMBO) -> str:
    """``<pasta>_<ano>@<carimbo>.json``, ou ``<pasta>@<carimbo>.json`` na dimensão."""
    base = dataset if ano is None else f"{dataset}_{ano}"
    return f"{base}@{carimbo}.json"


def _bruto(
    raiz: Path,
    dataset: str,
    linhas: list[dict[str, Any]],
    ano: int | None,
    carimbo: str = CARIMBO,
) -> Path:
    spec = DATASETS[dataset]
    caminho = raiz / spec.group / _nome(dataset, ano, carimbo)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(serialize_rows(spec, linhas))
    return caminho


@pytest.fixture
def raw(tmp_path: Path) -> Path:
    raiz = tmp_path / "raw"
    for dataset, (fixture, ano) in FONTES.items():
        _bruto(raiz, dataset, _linhas(fixture), ano)
    return raiz


def _dataset_dir(lake: Path, dataset: str) -> Path:
    return lake / "bcb-microdados" / dataset


def test_o_conversor_declara_os_dezessete_datasets_novos_e_os_seis_antigos() -> None:
    assert len(ODATA_DATASETS) == 17
    assert converter.datasets() == TODOS
    assert TODOS[:6] == [
        "scr",
        "estban-municipio",
        "estban-agencia",
        "cosif",
        "pix-municipio-transacoes",
        "scr-sub-regiao",
    ]
    assert set(ODATA_DATASETS) == set(DATASETS)


def test_converte_tudo_conforme_o_contrato_do_lake(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    res = converter.convert(raw, lake)
    assert res.errors == [] and res.converted == len(FONTES) and res.skipped == 0
    for dataset in FONTES:
        assert check_dataset(_dataset_dir(lake, dataset)) == [], dataset


def test_fidelidade_nenhuma_coluna_nem_linha_e_perdida(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake)
    for dataset, (fixture, ano) in FONTES.items():
        linhas = _linhas(fixture)
        # cada coluna da fonte vira a coluna do contrato que a declara (nome_na_fonte)
        nomes = {
            chave_de_casamento(fonte): campo.name
            for campo in contrato(dataset).fields
            for fonte in campo.nome_na_fonte
        }
        colunas_da_fonte = {nomes[chave_de_casamento(c)] for r in linhas for c in r}
        df = pl.read_parquet(next(_dataset_dir(lake, dataset).rglob("*.parquet")))
        assert set(df.columns) == colunas_da_fonte, dataset  # a partição não é coluna
        assert df.height == len(linhas), dataset
        partido = "ano=" in str(next(_dataset_dir(lake, dataset).rglob("*.parquet")))
        assert partido == (ano is not None), dataset


def test_nulos_e_valores_da_fonte_chegam_intactos(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake)
    selic = _linhas("focus_selic_2026.json")
    df = pl.read_parquet(
        next(_dataset_dir(lake, "expectativas-selic").rglob("*.parquet"))
    )
    chave = ["data_expectativa", "reuniao", "codigo_base_calculo"]
    esperado = {(r["Data"], r["Reuniao"], str(r["baseCalculo"])): r for r in selic}
    for linha in df.iter_rows(named=True):
        fonte = esperado[
            (
                linha["data_expectativa"].isoformat(),
                linha["reuniao"],
                linha["codigo_base_calculo"],
            )
        ]
        assert linha["media"] == fonte["Media"]
        assert linha["mediana"] == fonte["Mediana"]
        assert linha["desvio_padrao"] == fonte["DesvioPadrao"]
        assert linha["quantidade_respondentes"] == fonte["numeroRespondentes"]
    assert df.select(chave).unique().height == df.height  # a chave natural é única


def test_tipos(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake)

    def esquema(dataset: str) -> dict[str, Any]:
        return dict(
            pl.read_parquet(next(_dataset_dir(lake, dataset).rglob("*.parquet"))).schema
        )

    selic = esquema("expectativas-selic")
    assert selic["data_expectativa"] == pl.Date and selic["media"] == pl.Float64
    assert selic["quantidade_respondentes"] == pl.Int32
    assert selic["codigo_base_calculo"] == pl.String  # código, não contagem
    assert selic["reuniao"] == pl.String and selic["indicador"] == pl.String
    # o Top 5 da Selic tem colunas em minúsculas e o coeficiente de variação
    assert esquema("expectativas-top5-selic")["coeficiente_variacao"] == pl.Float64
    assert esquema("expectativas-anuais")["ano_projetado"] == pl.Int32
    assert esquema("expectativas-mensais")["competencia_projetada"] == pl.Date
    diaria = esquema("juros-diaria")
    assert diaria["data_inicio_periodo"] == pl.Date
    assert diaria["data_fim_periodo"] == pl.Date
    assert diaria["codigo_segmento"] == pl.String  # código com zeros à esquerda é texto
    assert diaria["cnpj_basico"] == pl.String and diaria["posicao"] == pl.Int32
    assert diaria["percentual_juros_ao_mes"] == pl.Float64
    mensal = esquema("juros-mensal")
    assert mensal["competencia"] == pl.Date and mensal["data_mes"] == pl.Date
    dim = esquema("expectativas-datas-referencia")
    assert dim["data_referencia_1"] == pl.Date


def test_juros_diaria_traz_os_codigos_que_a_outra_consulta_devolve_nulos(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake)
    df = pl.read_parquet(next(_dataset_dir(lake, "juros-diaria").rglob("*.parquet")))
    assert df["codigo_segmento"].null_count() == 0
    assert df["codigo_modalidade"].null_count() == 0


def test_segunda_conversao_pula_tudo_e_so_o_que_mudou_reconverte(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake)
    de_novo = converter.convert(raw, lake)
    assert (de_novo.converted, de_novo.skipped, de_novo.errors) == (0, len(FONTES), [])

    selic = _linhas("focus_selic_2026.json")
    selic[0]["Mediana"] = 1.0
    _bruto(raw, "expectativas-selic", selic, 2026)
    depois = converter.convert(raw, lake)
    assert (depois.converted, depois.skipped) == (1, len(FONTES) - 1)
    df = pl.read_parquet(
        next(_dataset_dir(lake, "expectativas-selic").rglob("*.parquet"))
    )
    assert df.height == len(selic) and 1.0 in df["mediana"].to_list()


def test_ano_novo_e_uma_particao_nova_e_a_antiga_fica(
    raw: Path, tmp_path: Path
) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake)
    de_2025 = [
        {**r, "Data": r["Data"].replace("2026", "2025")}
        for r in _linhas("focus_selic_2026.json")
    ]
    _bruto(raw, "expectativas-selic", de_2025, 2025)
    res = converter.convert(raw, lake)
    assert res.converted == 1 and res.errors == []
    diretorio = _dataset_dir(lake, "expectativas-selic")
    assert sorted(p.name for p in diretorio.glob("ano=*")) == ["ano=2025", "ano=2026"]
    assert check_dataset(diretorio) == []
    df = pl.scan_parquet(
        str(diretorio / "**/*.parquet"), hive_partitioning=True
    ).collect()
    assert sorted(df["ano"].unique().to_list()) == [2025, 2026]
    assert df.height == 2 * 192


def test_arquivo_com_linha_de_outro_ano_e_erro_e_nao_grava(tmp_path: Path) -> None:
    raiz = tmp_path / "raw"
    linhas = _linhas("focus_selic_2026.json")
    linhas[5]["Data"] = "2025-12-30"
    _bruto(raiz, "expectativas-selic", linhas, 2026)
    res = converter.convert(raiz, tmp_path / "lake")
    assert res.converted == 0 and len(res.errors) == 1
    assert "expectativas-selic_2026@" in res.errors[0] and "2025" in res.errors[0]
    assert not list((tmp_path / "lake").rglob("*.parquet"))


def test_arquivo_vazio_e_erro(tmp_path: Path) -> None:
    raiz = tmp_path / "raw" / "expectativas-selic"
    raiz.mkdir(parents=True)
    (raiz / _nome("expectativas-selic", 2026)).write_text('{"value":[]}')
    res = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert res.converted == 0 and "sem linhas" in res.errors[0]


def test_so_os_datasets_pedidos(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    res = converter.convert(raw, lake, datasets=["juros-mensal"])
    assert res.converted == 1
    assert [p.name for p in (lake / "bcb-microdados").iterdir()] == ["juros-mensal"]


def test_force_reconverte(raw: Path, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    converter.convert(raw, lake, datasets=["juros-mensal"])
    res = converter.convert(raw, lake, datasets=["juros-mensal"], force=True)
    assert res.converted == 1 and res.skipped == 0


def test_nome_fora_do_padrao_e_ignorado_sem_erro(raw: Path, tmp_path: Path) -> None:
    pasta = raw / "expectativas-selic"
    (pasta / "anotacao.json").write_text("{}")
    # outro conjunto, ou outro ano que não o do nome da pasta, não vale
    (pasta / _nome("expectativas-mensais", 2026)).write_text("{}")
    (pasta / "expectativas-selic_ano@20261207.json").write_text("{}")
    res = converter.convert(raw, tmp_path / "lake")
    assert res.errors == [] and res.converted == len(FONTES)


def test_o_ano_do_nome_vale_so_para_conjunto_com_data(tmp_path: Path) -> None:
    raiz = tmp_path / "raw" / "juros-parametros-consulta"
    raiz.mkdir(parents=True)
    linhas = _linhas("juros-parametros-consulta.json")
    (raiz / _nome("juros-parametros-consulta", 2026)).write_bytes(
        serialize_rows(DATASETS["juros-parametros-consulta"], linhas)
    )
    res = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert res.converted == 0 and res.errors == []


# --- inventário ----------------------------------------------------------------------


def _planejado(itens: list[Planned], caminho: Path) -> Planned:
    (item,) = [i for i in itens if i.path == caminho]
    return item


def test_inventario_lista_o_que_o_build_do_lake_deve_ver(raw: Path) -> None:
    (raw / "expectativas-selic" / "anotacao.pdf").write_bytes(b"%PDF")
    (
        raw / "expectativas-selic" / f"{_nome('expectativas-selic', 2026)}.tmp"
    ).write_bytes(b"x")
    antigo = raw / "scr" / "scr_2023@20240101.zip"
    novo = raw / "scr" / "scr_2023@20250101.zip"
    outro = raw / "estban-agencia" / "estban-agencia_2025-01@20250301.zip"
    pix = raw / "pix-municipio-transacoes" / "pix-municipio-transacoes_2025-09.json"
    cosif = raw / "cosif" / "cosif_bancos_2025-01@20250301.zip"
    for p in (antigo, novo, outro, pix, cosif):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"PK")
    itens = converter.inventory(raw)

    for dataset, (_, ano) in FONTES.items():
        item = _planejado(itens, raw / dataset / _nome(dataset, ano))
        assert (item.dataset, item.skip_reason) == (dataset, None)
    assert _planejado(itens, antigo).skip_reason == "superado"
    assert _planejado(itens, novo).dataset == "scr"
    assert _planejado(itens, outro).dataset == "estban-agencia"
    assert _planejado(itens, pix).dataset == "pix-municipio-transacoes"
    assert _planejado(itens, cosif).dataset == "cosif"
    assert (
        _planejado(itens, raw / "expectativas-selic" / "anotacao.pdf").skip_reason
        == "nao_tabular"
    )
    # sidecar de manifesto e temporário não são dado
    assert all(not i.path.name.endswith((".manifest.json", ".tmp")) for i in itens)


def test_inventario_sem_bruto_e_lista_vazia(tmp_path: Path) -> None:
    (tmp_path / "raw").mkdir()
    assert converter.inventory(tmp_path / "raw") == []


def test_inventario_serve_a_auditoria_do_lake(raw: Path) -> None:
    """``converter_inventory`` do core enxerga o ``inventory()`` do conversor."""
    from quantilica.core.lake import converter_inventory

    itens = converter_inventory(converter, raw)
    assert itens is not None and len(itens) == len(FONTES)
    assert {i.dataset for i in itens} == set(FONTES)


def test_dia_seguinte_sem_mudanca_na_fonte_nao_reconverte_o_lake(
    tmp_path: Path,
) -> None:
    """Regeração: sem ETag, o mesmo dado no dia seguinte não mexe no lake."""
    import datetime as dt

    spec = DATASETS["expectativas-selic"]
    fake = FakeOlinda({"ExpectativasMercadoSelic": _linhas("focus_selic_2026.json")})
    pasta = tmp_path / "raw" / "expectativas-selic"
    lake = tmp_path / "lake"

    def coletar(dia: dt.date) -> str:
        # como o plugin: o caminho leva o carimbo do dia, a vigente é a mais nova
        caminho = pasta / _nome("expectativas-selic", 2026, f"{dia:%Y%m%d}")
        with cliente(fake) as http:
            return sync_olinda_entry(
                olinda_page_fetcher(http, spec.url),
                spec,
                2026,
                caminho,
                previous=latest_version(caminho),
                today=dia,
                page_size=40,
            ).status

    assert coletar(dt.date(2026, 12, 7)) == "created"
    primeira = converter.convert(tmp_path / "raw", lake)
    assert (primeira.converted, primeira.errors) == (1, [])
    assert coletar(dt.date(2026, 12, 8)) == "unchanged"
    segunda = converter.convert(tmp_path / "raw", lake)
    assert (segunda.converted, segunda.skipped, segunda.errors) == (0, 1, [])
    # uma revisão dentro da janela muda o arquivo e reconverte só esse ano
    fake.conjuntos["ExpectativasMercadoSelic"][-1]["Mediana"] = 1.23
    assert coletar(dt.date(2026, 12, 9)) == "updated"
    terceira = converter.convert(tmp_path / "raw", lake)
    assert (terceira.converted, terceira.skipped) == (1, 0)
    # as três coletas deixaram duas versões (7 e 9); o lake lê só a mais nova
    assert sorted(p.name for p in pasta.glob("*.json") if "manifest" not in p.name) == [
        "expectativas-selic_2026@20261207.json",
        "expectativas-selic_2026@20261209.json",
    ]
    inventario = {i.path.name: i for i in converter.inventory(tmp_path / "raw")}
    assert inventario["expectativas-selic_2026@20261207.json"].skip_reason == "superado"
    assert inventario["expectativas-selic_2026@20261209.json"].dataset == (
        "expectativas-selic"
    )
