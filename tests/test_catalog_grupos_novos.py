"""Catálogo e descoberta dos grupos ``agencias``, ``pagamentos-*`` e ``sicor-*``."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from bcb_microdados_fetcher import catalog
from bcb_microdados_fetcher.client import BcbMicrodadosClient
from bcb_microdados_fetcher.constants import (
    AGENCIAS_DATASETS,
    MODO_ANO_MES,
    MODO_FUNCAO,
    OLINDA_ODATA_DATASETS,
    PAGAMENTOS_DATASETS,
    SICOR_DATASETS,
)
from bcb_microdados_fetcher.storage import DataRepository

from .olinda_fake import FakeOlinda, cliente

ANO = dt.date.today().year
NOVOS = [d.dataset for d in (*AGENCIAS_DATASETS, *PAGAMENTOS_DATASETS, *SICOR_DATASETS)]


def test_16_grupos_novos_e_os_apelidos_dos_temas() -> None:
    assert len(AGENCIAS_DATASETS) == 1
    assert len(PAGAMENTOS_DATASETS) == 12 and len(SICOR_DATASETS) == 3
    assert set(NOVOS) <= set(catalog.GROUPS) and set(NOVOS) <= set(
        OLINDA_ODATA_DATASETS
    )
    assert not {"pagamentos", "sicor"} & set(catalog.GROUPS)
    for apelido in ("pagamentos", "meios-pagamento"):
        assert catalog.resolve_group(apelido) == [
            d.dataset for d in PAGAMENTOS_DATASETS
        ]
    for apelido in ("sicor", "credito-rural"):
        assert catalog.resolve_group(apelido) == [d.dataset for d in SICOR_DATASETS]
    assert catalog.resolve_group("agencias") == ["agencias"]
    assert len(catalog.list_datasets("pagamentos")) == sum(
        len(catalog.GROUPS[d.dataset]["entries"]) for d in PAGAMENTOS_DATASETS
    )


def test_agencias_e_uma_entrada_sem_ano_com_a_consulta_inteira() -> None:
    (e,) = catalog.list_datasets("agencias")
    assert e["id"] == e["base_id"] == e["group"] == "agencias" and e["year"] is None
    assert e["url"] == (
        "https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/"
        "Agencias?$top=100000&$format=json"
    )
    assert e["extra"]["protocol"] == "olinda-odata"


def test_pagamentos_uma_entrada_por_ano_do_primeiro_ao_corrente() -> None:
    primeiros = {
        "pagamentos-meios-mensal": 2002,
        "pagamentos-meios-trimestral": 2015,
        "pagamentos-cartoes-transacoes": 2011,
        "pagamentos-cartoes-portador": 1999,
        "pagamentos-cartoes-intercambio": 1999,
        "pagamentos-cartoes-desconto": 1999,
        "pagamentos-estabelecimentos-credenciados": 1999,
        "pagamentos-estabelecimentos-uf": 2006,
        "pagamentos-terminais-pos-uf": 2006,
        "pagamentos-terminais-atm": 2006,
        "pagamentos-operacoes-intrabancarias": 2005,
        "pagamentos-transacoes-canal": 2005,
    }
    assert set(primeiros) == {d.dataset for d in PAGAMENTOS_DATASETS}
    for dataset, inicio in primeiros.items():
        anos = [e["year"] for e in catalog.list_datasets(dataset)]
        assert anos == list(range(inicio, ANO + 1)), dataset


def test_pagamentos_a_url_e_a_funcao_com_o_piso_do_ano_e_sem_filtro() -> None:
    por_id = {e["id"]: e for e in catalog.list_datasets("pagamentos")}
    e = por_id["pagamentos-cartoes-intercambio_2025"]
    assert e["url"] == (
        "https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/"
        "INTERCAMDA(trimestre=@trimestre)?@trimestre='20251'&$top=100000&$format=json"
    )
    assert "@AnoMes='202501'" in por_id["pagamentos-meios-mensal_2025"]["url"]
    for e in por_id.values():
        assert "$filter" not in e["url"] and "$skip" not in e["url"]
        assert "/_" not in e["url"]  # nunca o conjunto de entidades ``_Função`` (500)
    assert all(d.modo == MODO_FUNCAO for d in PAGAMENTOS_DATASETS)


def test_sicor_uma_entrada_por_ano_de_2013_e_url_do_primeiro_mes() -> None:
    for d in SICOR_DATASETS:
        assert d.modo == MODO_ANO_MES
        anos = [e["year"] for e in catalog.list_datasets(d.dataset)]
        assert anos == list(range(2013, ANO + 1))
    (e,) = [
        e
        for e in catalog.list_datasets("sicor")
        if e["id"] == "sicor-custeio-municipio-produto_2025"
    ]
    assert e["url"] == (
        "https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/"
        "CusteioMunicipioProduto?$filter=AnoEmissao%20eq%20'2025'%20and%20"
        "MesEmissao%20eq%20'01'&$top=100000&$format=json"
    )


def test_caminho_do_bruto_e_a_pasta_do_dataset_com_carimbo(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    dia = dt.date(2026, 12, 25)
    por_id = {e["id"]: e for e in catalog.list_datasets("sicor")}
    assert repo.path_for_entry(
        por_id["sicor-municipio-finalidade_2025"], last_modified=dia
    ) == (
        tmp_path
        / "sicor-municipio-finalidade"
        / "sicor-municipio-finalidade_2025@20261225.json"
    )
    (ag,) = catalog.list_datasets("agencias")
    assert repo.path_for_entry(ag, last_modified=dia) == (
        tmp_path / "agencias" / "agencias@20261225.json"
    )


# --- descoberta: o documento de cada serviço -----------------------------------------


def _servico_de(d) -> str:  # type: ignore[no-untyped-def]
    return d.service_url.split("/servico/")[-1].split("/")[0]


def _fake(*, sem: str | None = None, extra: str | None = None) -> FakeOlinda:
    """Documentos como os da fonte: o MPV lista cada função e o conjunto ``_Função``."""
    conjuntos: dict[str, list] = {}
    servicos: dict[str, str] = {}
    for d in (*AGENCIAS_DATASETS, *PAGAMENTOS_DATASETS, *SICOR_DATASETS):
        conjuntos[d.entity_set] = []
        servicos[d.entity_set] = _servico_de(d)
    for d in PAGAMENTOS_DATASETS:
        conjuntos[f"_{d.entity_set}"] = []
        servicos[f"_{d.entity_set}"] = "MPV_DadosAbertos"
    for outro in ("Faixa", "RegiaoUF", "SegmentoIF"):  # os do SICOR fora do escopo
        conjuntos[outro] = []
        servicos[outro] = "SICOR"
    if sem:
        conjuntos.pop(sem)
    if extra:
        conjuntos[extra] = []
        servicos[extra] = "SICOR"
    return FakeOlinda(conjuntos, servicos=servicos)


def _descobrir(fake: FakeOlinda) -> catalog.DiscoveryReport:
    api = BcbMicrodadosClient(client=cliente(fake))
    return catalog.discover(api, scr=False, odata_services=True)


def _falhas(rep: catalog.DiscoveryReport) -> list[tuple[str, str, str]]:
    return [f for f in rep.failures if f[0] in NOVOS]


def test_documentos_dos_tres_servicos_conferidos_sem_falha_nem_aviso() -> None:
    rep = _descobrir(_fake())
    assert _falhas(rep) == [] and rep.odata_inconclusive == []
    assert rep.odata_novos == []  # nem os ``_Função`` nem os 14 do SICOR fora do escopo


def test_funcao_que_sumiu_do_documento_e_falha_so_do_grupo_dela() -> None:
    rep = _descobrir(_fake(sem="INTERCAMDA"))
    (falha,) = _falhas(rep)
    assert falha[0] == "pagamentos-cartoes-intercambio"
    assert "pagamentos/INTERCAMDA" in falha[1]


def test_conjunto_novo_do_sicor_so_avisa() -> None:
    rep = _descobrir(_fake(extra="CusteioNovoMunicipio"))
    assert rep.odata_novos == ["sicor/CusteioNovoMunicipio"]
    assert _falhas(rep) == []


def test_sem_descoberta_os_grupos_novos_funcionam_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(catalog, "_REPORT", None)
    for apelido in ("agencias", "pagamentos", "sicor"):
        assert catalog.group_failures(apelido) == []
        assert catalog.list_datasets(apelido)
