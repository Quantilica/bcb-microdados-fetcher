"""Catálogo e descoberta dos grupos ``expectativas`` (Focus) e ``juros``."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from bcb_microdados_fetcher import catalog
from bcb_microdados_fetcher.client import BcbMicrodadosClient
from bcb_microdados_fetcher.constants import (
    EXPECTATIVAS_DATASETS,
    JUROS_DATASETS,
    OLINDA_ODATA_DATASETS,
)
from bcb_microdados_fetcher.storage import DataRepository

from .olinda_fake import FakeOlinda, cliente

FIX = Path(__file__).parent / "fixtures" / "olinda"
ANO = dt.date.today().year
#: primeiro ano com dados de cada conjunto com data (sondado na fonte em 12/2026).
PRIMEIRO_ANO = {
    "expectativas_mensais": 2000,
    "expectativas_anuais": 1999,
    "expectativas_top5_mensais": 2001,
    "expectativas_top5_anuais": 2001,
    "expectativas_trimestrais": 2001,
    "expectativas_top5_selic": 2004,
    "expectativas_inflacao_12_meses": 2001,
    "expectativas_selic": 2004,
    "expectativas_top5_trimestrais": 2021,
    "expectativas_top5_inflacao_12_meses": 2001,
    "expectativas_inflacao_24_meses": 2021,
    "expectativas_top5_inflacao_24_meses": 2021,
    "juros_mensal": 2012,
    "juros_diaria": 2012,
}
DIMENSOES = {
    "expectativas_datas_referencia",
    "juros_parametros_consulta",
    "juros_consulta_datas",
}


def test_os_treze_conjuntos_do_focus_e_os_quatro_dos_juros() -> None:
    assert len(EXPECTATIVAS_DATASETS) == 13
    assert len(JUROS_DATASETS) == 4
    assert len(OLINDA_ODATA_DATASETS) == 17
    assert {d.entity_set for d in EXPECTATIVAS_DATASETS} == {
        "ExpectativaMercadoMensais",
        "ExpectativasMercadoAnuais",
        "ExpectativasMercadoTop5Mensais",
        "ExpectativasMercadoTop5Anuais",
        "ExpectativasMercadoTrimestrais",
        "ExpectativasMercadoTop5Selic",
        "ExpectativasMercadoInflacao12Meses",
        "ExpectativasMercadoSelic",
        "ExpectativaMercadoTop5Trimestral",
        "ExpectativasMercadoTop5Inflacao12Meses",
        "ExpectativasMercadoInflacao24Meses",
        "ExpectativasMercadoTop5Inflacao24Meses",
        "DatasReferencia",
    }
    assert {d.entity_set for d in JUROS_DATASETS} == {
        "TaxasJurosMensalPorMes",
        "ConsultaUnificada",  # com os códigos de segmento e de modalidade
        "ParametrosConsulta",
        "ConsultaDatas",
    }


def test_grupos_entram_no_catalogo_com_apelidos() -> None:
    assert {"expectativas", "juros"} <= set(catalog.GROUPS)
    assert catalog.list_datasets("focus") == catalog.list_datasets("expectativas")
    assert catalog.list_datasets("taxas_juros") == catalog.list_datasets("juros")


def test_uma_entrada_por_conjunto_e_ano_do_primeiro_ao_corrente() -> None:
    entradas = catalog.list_datasets("expectativas") + catalog.list_datasets("juros")
    por_base: dict[str, list[dict]] = {}
    for e in entradas:
        por_base.setdefault(e["base_id"], []).append(e)
    assert set(por_base) == set(OLINDA_ODATA_DATASETS)
    for base, itens in por_base.items():
        if base in DIMENSOES:
            assert [i["year"] for i in itens] == [None]
            assert itens[0]["id"] == base
        else:
            anos = [i["year"] for i in itens]
            assert anos == list(range(PRIMEIRO_ANO[base], ANO + 1)), base
            assert {i["id"] for i in itens} == {f"{base}_{a}" for a in anos}


def test_entrada_traz_a_consulta_da_primeira_pagina() -> None:
    (e,) = [
        e
        for e in catalog.list_datasets("expectativas")
        if e["id"] == "expectativas_selic_2026"
    ]
    assert e["url"] == (
        "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
        "ExpectativasMercadoSelic?$filter=Data%20ge%20'2026-01-01'%20and%20Data%20le%20"
        "'2026-12-31'&$orderby=Data,Indicador,Reuniao,baseCalculo&$top=20000&$format=json"
    )
    assert e["ext"] == "json" and e["group"] == "expectativas"
    assert e["extra"]["stable_name"] and e["extra"]["protocol"] == "olinda-odata"
    (m,) = [e for e in catalog.list_datasets("juros") if e["id"] == "juros_mensal_2026"]
    assert "$filter=anoMes%20ge%20'2026-01'%20and%20anoMes%20le%20'2026-12'" in m["url"]
    (d,) = [e for e in catalog.list_datasets("juros") if e["id"] == "juros_diaria_2026"]
    assert "ConsultaUnificada?" in d["url"]
    assert (
        "InicioPeriodo,FimPeriodo,codigoSegmento,codigoModalidade,Posicao" in d["url"]
    )


def test_urls_sem_espaco_nem_mais_nem_conjunto_de_entidades_invalido() -> None:
    for e in catalog.list_datasets("expectativas") + catalog.list_datasets("juros"):
        assert "+" not in e["url"] and " " not in e["url"] and "/_" not in e["url"]
        assert e["url"].startswith("https://olinda.bcb.gov.br/olinda/servico/")


def test_caminho_do_bruto_e_estavel_e_sem_carimbo(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    entradas = {e["id"]: e for e in catalog.list_datasets("expectativas")}
    caminho = repo.path_for_entry(entradas["expectativas_top5_selic_2026"])
    assert caminho == tmp_path / "expectativas" / "expectativas_top5_selic_2026.json"
    dim = repo.path_for_entry(entradas["expectativas_datas_referencia"])
    assert dim == tmp_path / "expectativas" / "expectativas_datas_referencia.json"
    # os grupos antigos seguem como eram
    pix = catalog.list_datasets("pix")[0]
    assert repo.path_for_entry(pix).name == "pix_municipio_transacoes_2020-11.json"


# --- descoberta (documento do serviço) -----------------------------------------------


def _fake_servicos(*, sem: str | None = None, extra: str | None = None) -> FakeOlinda:
    conjuntos = {d.entity_set: [] for d in OLINDA_ODATA_DATASETS.values()}
    conjuntos["TaxasJurosDiariaPorInicioPeriodo"] = []  # conhecido e ignorado
    if sem:
        conjuntos.pop(sem)
    servicos = {
        d.entity_set: d.service_url.split("/servico/")[-1].split("/")[0]
        for d in OLINDA_ODATA_DATASETS.values()
    }
    servicos["TaxasJurosDiariaPorInicioPeriodo"] = "taxaJuros"
    if extra:
        conjuntos[extra] = []
        servicos[extra] = "Expectativas"
    return FakeOlinda(conjuntos, servicos=servicos)


def _falhas(rep: catalog.DiscoveryReport) -> list[tuple[str, str, str]]:
    """Falhas dos dois grupos novos (o servidor falso não serve o site do BCB)."""
    return [f for f in rep.failures if f[0] in ("expectativas", "juros")]


def _api(fake: FakeOlinda) -> BcbMicrodadosClient:
    return BcbMicrodadosClient(client=cliente(fake))


def test_descoberta_nao_consulta_os_servicos_por_padrao() -> None:
    fake = _fake_servicos()
    catalog.discover(_api(fake), scr=False)
    assert not any("/odata/?" in u for u in fake.urls)


def test_documento_do_servico_conferido_sem_falha_nem_aviso() -> None:
    rep = catalog.discover(_api(_fake_servicos()), scr=False, odata_services=True)
    assert rep.group_failures("expectativas") == []
    assert rep.group_failures("juros") == []
    assert rep.odata_novos == [] and rep.odata_inconclusive == []
    assert len(rep.entries["expectativas"]) == len(
        catalog.list_datasets("expectativas")
    )


def test_conjunto_declarado_que_sumiu_do_servico_e_falha_do_grupo() -> None:
    fake = _fake_servicos(sem="ExpectativasMercadoSelic")
    rep = catalog.discover(_api(fake), scr=False, odata_services=True)
    (falha,) = rep.group_failures("expectativas")
    assert "expectativas/ExpectativasMercadoSelic" in falha and "ausente" in falha
    assert rep.group_failures("juros") == []


def test_conjunto_novo_no_servico_so_avisa() -> None:
    fake = _fake_servicos(extra="ExpectativasMercadoNovo")
    rep = catalog.discover(_api(fake), scr=False, odata_services=True)
    assert rep.odata_novos == ["expectativas/ExpectativasMercadoNovo"]
    assert _falhas(rep) == []


def test_documento_fora_do_ar_nao_derruba_o_catalogo_estatico() -> None:
    class Fora(FakeOlinda):
        def _responder(self, request):  # type: ignore[no-untyped-def]
            import httpx2

            return httpx2.Response(503, text="indisponível")

    rep = catalog.discover(_api(Fora()), scr=False, odata_services=True)
    assert sorted(rep.odata_inconclusive) == ["expectativas", "juros"]
    assert _falhas(rep) == []
    assert rep.entries["expectativas"] and rep.entries["juros"]


def test_group_failures_dos_novos_grupos_sem_descoberta_e_vazio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(catalog, "_REPORT", None)  # BCB_DISCOVER=0: catálogo estático
    assert catalog.group_failures("expectativas") == []
    assert catalog.group_failures("focus") == []
    assert catalog.group_failures("juros") == []
    assert catalog.list_datasets("juros")  # funciona offline


def test_servico_gravado_tem_os_treze_conjuntos() -> None:
    nomes = {
        r["name"]
        for r in json.loads((FIX / "servico_expectativas.json").read_text())["value"]
    }
    declarados = {d.entity_set for d in EXPECTATIVAS_DATASETS}
    assert nomes == declarados
