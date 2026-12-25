"""Catálogos sem ano final fixo: SCR.data, Olinda mensal e OData anual na virada.

Congela o relógio (por ``today=`` onde a função aceita e pelo módulo ``catalog`` onde
ela lê ``date.today()``) em 31/12/2026, 01/01/2027, 15/01/2027 e 2028, e prova que o
ano ou o mês novo entra no catálogo sem editar código. Sem rede.
"""

from __future__ import annotations

import datetime as dt
import types

import pytest

from bcb_microdados_fetcher import catalog
from bcb_microdados_fetcher.client import BcbMicrodadosClient
from bcb_microdados_fetcher.constants import (
    OLINDA_ODATA_DATASETS,
    SCR_DATASET,
    SCR_START_YEAR,
)

from .test_discovery import FakeHttp

D = dt.date

_OLINDA_INICIO = {g: meta["start"] for g, meta in catalog.OLINDA_GROUPS.items()}


def _congela(monkeypatch: pytest.MonkeyPatch, hoje: dt.date) -> None:
    class _Hoje(dt.date):
        @classmethod
        def today(cls) -> _Hoje:
            return cls(hoje.year, hoje.month, hoje.day)

    monkeypatch.setattr(catalog, "dt", types.SimpleNamespace(date=_Hoje))


# --- SCR.data: um ZIP por ano ----


@pytest.mark.parametrize(
    ("hoje", "ultimo"),
    [
        (D(2026, 12, 31), 2026),
        (D(2027, 1, 1), 2027),
        (D(2027, 1, 15), 2027),
        (D(2028, 2, 1), 2028),
    ],
)
def test_scr_vai_ate_o_ano_corrente(
    monkeypatch: pytest.MonkeyPatch, hoje: dt.date, ultimo: int
) -> None:
    _congela(monkeypatch, hoje)
    anos = [e.year for e in catalog._build_scr_entries()]
    assert anos == list(range(SCR_START_YEAR, ultimo + 1))


def test_scr_ano_novo_usa_o_padrao_de_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _congela(monkeypatch, D(2027, 1, 15))
    por_ano = {e.year: e for e in catalog._build_scr_entries()}
    assert por_ano[2027].id == f"{SCR_DATASET}_2027"
    assert por_ano[2027].url == por_ano[2026].url.replace("2026", "2027")


def test_descoberta_do_scr_sonda_o_ano_seguinte_na_virada(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Em janeiro/2027 o HEAD cobre 2027 e 2028; só o que existe entra."""
    _congela(monkeypatch, D(2027, 1, 15))
    http = FakeHttp(scr_years=set(range(2012, 2028)), olinda_last=202612)
    rep = catalog.discover(BcbMicrodadosClient(client=http))  # type: ignore[arg-type]
    assert [e.year for e in rep.entries[SCR_DATASET]][-2:] == [2026, 2027]
    # o ano seguinte ao corrente é sondado e fica de fora enquanto responde 404
    assert any("2028" in url for url in http.heads)
    assert not any(e.year == 2028 for e in rep.entries[SCR_DATASET])


# --- Olinda mensal (Pix e SCR por sub-região): um JSON por mês ----


@pytest.mark.parametrize("grupo", sorted(_OLINDA_INICIO))
def test_olinda_mensal_cruza_o_ano_sem_pular_mes(grupo: str) -> None:
    def meses(hoje: dt.date) -> list[tuple[int, int]]:
        return [
            (e.year, e.month)
            for e in catalog._build_olinda_entries(grupo, today=hoje)
            if e.year is not None and e.month is not None
        ]

    dezembro = meses(D(2026, 12, 31))
    janeiro = meses(D(2027, 1, 1))
    assert dezembro[0] == _OLINDA_INICIO[grupo]
    assert dezembro[-1] == (2026, 12)
    assert janeiro == [*dezembro, (2027, 1)]
    assert meses(D(2027, 1, 15))[-1] == (2027, 1)
    assert meses(D(2028, 2, 1))[-1] == (2028, 2)
    assert len(meses(D(2028, 2, 1))) == len(set(meses(D(2028, 2, 1))))


@pytest.mark.parametrize("grupo", sorted(_OLINDA_INICIO))
def test_olinda_mes_novo_usa_o_padrao_de_id_e_url(grupo: str) -> None:
    entrada = catalog._build_olinda_entries(grupo, today=D(2027, 1, 15))[-1]
    assert entrada.id == f"{grupo}_2027-01"
    assert "202701" in entrada.url


# --- OData (Focus e juros): um arquivo por ano ----

_ANUAIS = sorted(g for g, s in OLINDA_ODATA_DATASETS.items() if s.key is not None)


@pytest.mark.parametrize("grupo", _ANUAIS)
def test_odata_anual_vai_ate_o_ano_corrente(grupo: str) -> None:
    inicio = OLINDA_ODATA_DATASETS[grupo].start_year
    assert inicio is not None

    def anos(hoje: dt.date) -> list[int | None]:
        return [e.year for e in catalog._build_odata_entries(grupo, today=hoje)]

    assert anos(D(2026, 12, 31)) == list(range(inicio, 2027))
    assert anos(D(2027, 1, 1)) == list(range(inicio, 2028))
    assert anos(D(2027, 1, 15)) == list(range(inicio, 2028))
    assert anos(D(2028, 2, 1)) == list(range(inicio, 2029))


def test_odata_ano_novo_filtra_pelo_proprio_ano() -> None:
    grupo = _ANUAIS[0]
    entrada = catalog._build_odata_entries(grupo, today=D(2027, 1, 15))[-1]
    assert entrada.id == f"{OLINDA_ODATA_DATASETS[grupo].dataset}_2027"
    assert "2027-" in entrada.url and "2026-" not in entrada.url


# --- OData de pagamentos e SICOR: o ano novo muda o piso e o filtro, não só a lista --


@pytest.mark.parametrize(
    ("grupo", "esperado"),
    [
        ("pagamentos-estabelecimentos-uf", "@trimestre='20271'"),
        ("pagamentos-cartoes-transacoes", "@trimestre='20271'"),
        ("pagamentos-meios-mensal", "@AnoMes='202701'"),
        ("sicor-custeio-municipio-produto", "AnoEmissao%20eq%20'2027'"),
        ("sicor-municipio-finalidade", "AnoEmissao%20eq%20'2027'"),
    ],
)
def test_odata_funcao_e_sicor_ano_novo_usa_o_piso_e_o_filtro_do_proprio_ano(
    grupo: str, esperado: str
) -> None:
    entradas = catalog._build_odata_entries(grupo, today=D(2027, 1, 15))
    assert [e.year for e in entradas][-2:] == [2026, 2027]
    nova = entradas[-1]
    assert nova.id == f"{grupo}_2027" and esperado in nova.url
    assert "2027" not in entradas[-2].url


def test_agencias_e_dimensao_e_nao_ganha_ano_na_virada() -> None:
    for hoje in (D(2026, 12, 31), D(2027, 1, 1), D(2028, 2, 1)):
        (entrada,) = catalog._build_odata_entries("agencias", today=hoje)
        assert entrada.id == "agencias" and entrada.year is None


def test_agencias_retrato_atravessa_a_virada_de_mes_e_de_ano(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """A entrada do catálogo é uma só; o ano e o mês vêm da posição, não do relógio."""
    from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS
    from bcb_microdados_fetcher.odata_sync import (
        data_do_retrato,
        latest_retrato,
        retrato_filename,
    )

    spec = OLINDA_ODATA_DATASETS["agencias"]
    for hoje in (D(2026, 12, 31), D(2027, 1, 1), D(2027, 1, 31), D(2028, 2, 1)):
        (entrada,) = catalog._build_odata_entries("agencias", today=hoje)
        assert entrada.id == "agencias" and entrada.year is None
    pasta = tmp_path / "agencias"
    pasta.mkdir()
    # posição de 31/12 coletada em janeiro: o ano do nome é o da posição
    nomes = [
        retrato_filename(spec, D(2026, 11, 30), D(2026, 12, 2)),
        retrato_filename(spec, D(2026, 12, 31), D(2027, 1, 2)),
        retrato_filename(spec, D(2027, 1, 1), D(2027, 1, 3)),
        retrato_filename(spec, D(2027, 2, 1), D(2027, 2, 3)),
    ]
    assert nomes[1] == "agencias_2026-12-31@20270102.json"
    for nome in nomes[:3]:
        (pasta / nome).write_text("{}")
        assert data_do_retrato(spec, pasta / nome) is not None
    # a mais recente é a de maior data de posição, e não a de maior carimbo de nome
    assert latest_retrato(pasta, spec) == pasta / nomes[2]
    (pasta / nomes[3]).write_text("{}")
    assert latest_retrato(pasta, spec) == pasta / nomes[3]
