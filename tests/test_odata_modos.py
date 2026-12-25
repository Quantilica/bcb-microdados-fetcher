"""Sync dos grupos ``agencias``, ``pagamentos-*`` e ``sicor-*`` do Olinda.

Três jeitos de consultar a fonte, cada um com a recusa que a fonte faz de verdade
(sondada em 2026-12-25): a dimensão ``agencias`` (uma consulta, retrato do dia); as
funções de meios de pagamento (parâmetro de piso do período; ``$filter``, ``$orderby``
e ``$skip`` dão 500) e os conjuntos do SICOR (um pedido por mês, ``$top`` até 100 mil).
Servidor falso em cima do transporte do cliente HTTP, com linhas gravadas da API.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.exceptions import FetchError
from quantilica.core.manifests import read_manifest_sidecar
from quantilica.core.retry import RetryError

from bcb_microdados_fetcher import odata_sync
from bcb_microdados_fetcher.client import olinda_page_fetcher
from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS as DATASETS
from bcb_microdados_fetcher.odata_sync import (
    is_frozen,
    read_rows,
    serialize_rows,
    sync_olinda_entry,
)

from .olinda_fake import FakeOlinda, Funcao, Relogio, cliente

FIX = Path(__file__).parent / "fixtures" / "olinda"
HOJE = dt.date(2026, 12, 25)


def _linhas(nome: str) -> list[dict[str, Any]]:
    return json.loads((FIX / nome).read_text(encoding="utf-8"))["value"]


def _sync(
    fake: FakeOlinda,
    dataset: str,
    ano: int | None,
    pasta: Path,
    *,
    hoje: dt.date = HOJE,
    force: bool = False,
    relogio: Relogio | None = None,
    attempts: int = 3,
):
    spec = DATASETS[dataset]
    nome = dataset if ano is None else f"{dataset}_{ano}"
    caminho = pasta / dataset / f"{nome}@{hoje:%Y%m%d}.json"
    previous = odata_sync.latest_version(caminho)
    with cliente(fake, relogio, attempts=attempts) as http:
        return sync_olinda_entry(
            olinda_page_fetcher(http, spec.url),
            spec,
            ano,
            caminho,
            previous=previous,
            today=hoje,
            force=force,
        )


def _versoes(pasta: Path) -> list[str]:
    """Nomes dos arquivos de dados da pasta (sem os sidecars de manifesto)."""
    return sorted(
        p.name for p in pasta.glob("*.json") if not p.name.endswith(".manifest.json")
    )


def _trimestre_de_data(valor: str) -> str:
    """``2026-09-30`` -> ``20263``: o texto comparável com o piso da função."""
    ano, mes = valor[:4], int(valor[5:7])
    return f"{ano}{(mes - 1) // 3 + 1}"


# --- agencias: o retrato diário, um arquivo por data da posição --------------------


@pytest.fixture
def agencias() -> list[dict[str, Any]]:
    return _linhas("agencias_amostra.json")  # posição 23/12/2026


def _na_posicao(linhas: list[dict[str, Any]], dia: str) -> list[dict[str, Any]]:
    """O mesmo cadastro, publicado com outra posição (``DD/MM/AAAA``)."""
    return [{**r, "Posicao": dia} for r in linhas]


def _dias(n: int) -> dt.date:
    return HOJE + dt.timedelta(days=n)


def test_agencias_e_uma_consulta_so_sem_filtro_e_o_nome_leva_a_posicao(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": agencias})
    out = _sync(fake, "agencias", None, tmp_path)
    assert out.status == "created" and out.rows == out.fetched == len(agencias)
    assert out.pages == 1 and fake.pedidos_de_dados() == 1
    assert "$filter" not in fake.urls[-1] and "$skip" not in fake.urls[-1]
    # a data do nome é a da posição (23/12), não a do relógio (25/12, que é o carimbo)
    assert out.path.name == "agencias_2026-12-23@20261225.json"
    manifesto = read_manifest_sidecar(out.path)
    assert manifesto is not None and manifesto.dataset_id == "agencias"
    assert manifesto.metadata["rows"] == len(agencias)
    assert manifesto.metadata["posicao"] == "2026-12-23"


def test_agencias_mesma_posicao_em_dois_dias_e_um_arquivo_so(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": agencias})
    primeira = _sync(fake, "agencias", None, tmp_path)
    segunda = _sync(fake, "agencias", None, tmp_path, hoje=_dias(1))
    assert segunda.status == "unchanged" and segunda.path == primeira.path
    assert _versoes(tmp_path / "agencias") == ["agencias_2026-12-23@20261225.json"]
    # a verificação do dia fica no sidecar, sem versão nova do bruto
    assert read_manifest_sidecar(primeira.path).metadata["verified_on"] == "2026-12-26"  # type: ignore[union-attr]
    terceira = _sync(fake, "agencias", None, tmp_path, hoje=_dias(2))
    assert terceira.status == "unchanged"
    assert _versoes(tmp_path / "agencias") == ["agencias_2026-12-23@20261225.json"]


def test_agencias_mesmo_dia_nao_consulta_de_novo(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": agencias})
    _sync(fake, "agencias", None, tmp_path)
    antes = fake.pedidos_de_dados()
    outra = _sync(fake, "agencias", None, tmp_path)
    assert outra.status == "verified-today" and fake.pedidos_de_dados() == antes


def test_agencias_posicao_nova_e_arquivo_novo_e_o_anterior_fica_intacto(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": agencias})
    primeira = _sync(fake, "agencias", None, tmp_path)
    bytes_antes = primeira.path.read_bytes()
    fake.conjuntos["Agencias"] = _na_posicao(agencias, "24/12/2026")
    out = _sync(fake, "agencias", None, tmp_path, hoje=_dias(1))
    assert out.status == "created" and out.rows == len(agencias)
    assert out.path.name == "agencias_2026-12-24@20261226.json"
    assert _versoes(tmp_path / "agencias") == [
        "agencias_2026-12-23@20261225.json",
        "agencias_2026-12-24@20261226.json",
    ]
    assert primeira.path.read_bytes() == bytes_antes


def test_agencias_republicacao_da_mesma_posicao_com_outro_conteudo_e_versao_nova(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": agencias})
    _sync(fake, "agencias", None, tmp_path)
    nova = {**agencias[0], "CnpjSequencial": "9999"}  # mesma posição, uma linha a mais
    fake.conjuntos["Agencias"] = [*agencias, nova]
    out = _sync(fake, "agencias", None, tmp_path, hoje=_dias(1))
    assert out.status == "updated" and out.rows == len(agencias) + 1
    assert _versoes(tmp_path / "agencias") == [
        "agencias_2026-12-23@20261225.json",
        "agencias_2026-12-23@20261226.json",
    ]
    # a versão vigente da posição é a de maior carimbo
    vigente = odata_sync.latest_retrato(tmp_path / "agencias", DATASETS["agencias"])
    assert vigente == out.path
    # e a mesma republicação no mesmo dia reescreve a versão do dia, sem outra
    fake.conjuntos["Agencias"] = [*agencias, nova, {**nova, "CnpjSequencial": "9998"}]
    de_novo = _sync(fake, "agencias", None, tmp_path, hoje=_dias(1), force=True)
    assert de_novo.status == "updated" and de_novo.path == out.path
    assert len(_versoes(tmp_path / "agencias")) == 2


def test_agencias_dia_sem_coleta_e_lacuna_e_nao_erro(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": agencias})
    _sync(fake, "agencias", None, tmp_path)  # 25/12: posição 23
    fake.conjuntos["Agencias"] = _na_posicao(agencias, "28/12/2026")
    out = _sync(fake, "agencias", None, tmp_path, hoje=_dias(3))  # 28/12: pulou 24-27
    assert out.status == "created"
    assert _versoes(tmp_path / "agencias") == [
        "agencias_2026-12-23@20261225.json",
        "agencias_2026-12-28@20261228.json",
    ]


def test_agencias_virada_de_mes_e_de_ano_tem_arquivo_por_posicao(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"Agencias": _na_posicao(agencias, "31/12/2026")})
    _sync(fake, "agencias", None, tmp_path, hoje=dt.date(2027, 1, 2))
    fake.conjuntos["Agencias"] = _na_posicao(agencias, "01/01/2027")
    out = _sync(fake, "agencias", None, tmp_path, hoje=dt.date(2027, 1, 3))
    assert out.status == "created"
    assert _versoes(tmp_path / "agencias") == [
        "agencias_2026-12-31@20270102.json",
        "agencias_2027-01-01@20270103.json",
    ]
    # a posição mais recente atravessa a virada de ano (comparação por data)
    assert odata_sync.latest_retrato(tmp_path / "agencias", DATASETS["agencias"]) == (
        out.path
    )


def test_agencias_retrato_que_encolhe_demais_e_recusado(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    muitas = [{**agencias[0], "CnpjSequencial": f"{i:04d}"} for i in range(100)]
    fake = FakeOlinda({"Agencias": muitas})
    _sync(fake, "agencias", None, tmp_path)
    fake.conjuntos["Agencias"] = _na_posicao(muitas[:50], "24/12/2026")
    with pytest.raises(FetchError, match="o arquivo foi mantido"):
        _sync(fake, "agencias", None, tmp_path, hoje=_dias(1))
    assert _versoes(tmp_path / "agencias") == ["agencias_2026-12-23@20261225.json"]


@pytest.mark.parametrize(
    ("mexer", "msg"),
    [
        (lambda ls: [*ls[:-1], {**ls[-1], "Posicao": "22/12/2026"}], "um: retrato"),
        (lambda ls: _na_posicao(ls, "2026-12-23"), "ilegível"),
        (lambda ls: _na_posicao(ls, "26/12/2026"), "posterior a hoje"),
        (
            lambda ls: [{k: v for k, v in r.items() if k != "Posicao"} for r in ls],
            "ilegível",
        ),
    ],
)
def test_agencias_posicao_ausente_mista_ilegivel_ou_futura_nao_grava_nada(
    tmp_path: Path, agencias: list[dict[str, Any]], mexer: Any, msg: str
) -> None:
    fake = FakeOlinda({"Agencias": mexer(agencias)})
    with pytest.raises(FetchError, match=msg):
        _sync(fake, "agencias", None, tmp_path)
    assert _versoes(tmp_path / "agencias") == []


def test_agencias_fonte_que_volta_a_posicao_antiga_guarda_com_aviso(
    tmp_path: Path, agencias: list[dict[str, Any]], caplog: pytest.LogCaptureFixture
) -> None:
    fake = FakeOlinda({"Agencias": _na_posicao(agencias, "24/12/2026")})
    _sync(fake, "agencias", None, tmp_path)
    fake.conjuntos["Agencias"] = agencias  # 23/12, anterior à guardada
    with caplog.at_level("WARNING"):
        out = _sync(fake, "agencias", None, tmp_path, hoje=_dias(1))
    assert out.status == "created" and "anterior à mais recente" in caplog.text
    assert len(_versoes(tmp_path / "agencias")) == 2


def test_agencias_o_nome_antigo_do_ensaio_nao_conta_como_retrato(
    tmp_path: Path, agencias: list[dict[str, Any]]
) -> None:
    pasta = tmp_path / "agencias"
    pasta.mkdir()
    (pasta / "agencias@20261225.json").write_bytes(
        serialize_rows(DATASETS["agencias"], agencias)
    )
    assert odata_sync.latest_retrato(pasta, DATASETS["agencias"]) is None
    fake = FakeOlinda({"Agencias": agencias})
    out = _sync(fake, "agencias", None, tmp_path)
    assert out.status == "created"  # o antigo não é a base de comparação


# --- pagamentos: funções com piso de período ------------------------------------------

#: dataset -> (função da fonte, fixture, coluna do período, conversão para o piso)
FUNCOES = {
    "pagamentos-estabelecimentos-uf": (
        "INFRESTADA",
        "pagamentos_infrestada.json",
        "trimestre",
        str,
    ),
    "pagamentos-meios-mensal": (
        "MeiosdePagamentosMensalDA",
        "pagamentos_meios_mensal.json",
        "AnoMes",
        str,
    ),
    "pagamentos-meios-trimestral": (
        "MeiosdePagamentosTrimestralDA",
        "pagamentos_meios_trimestral.json",
        "datatrimestre",
        _trimestre_de_data,
    ),
    "pagamentos-cartoes-transacoes": (
        "Quantidadeetransacoesdecartoes",
        "pagamentos_cartoes_transacoes.json",
        "trimestre",
        str,
    ),
    "pagamentos-cartoes-intercambio": (
        "INTERCAMDA",
        "pagamentos_cartoes_intercambio.json",
        "trimestre",
        str,
    ),
}


def _servidor_de_pagamentos() -> FakeOlinda:
    conjuntos = {fn: _linhas(fx) for fn, fx, _, _ in FUNCOES.values()}
    funcoes = {fn: Funcao(k, p) for fn, _, k, p in FUNCOES.values()}
    return FakeOlinda(conjuntos, funcoes=funcoes)


def _do_ano(linhas: list[dict[str, Any]], chave: str, ano: int) -> list[dict[str, Any]]:
    return [r for r in linhas if str(r[chave])[:4] == str(ano)]


@pytest.mark.parametrize("dataset", sorted(FUNCOES))
def test_funcao_devolve_so_o_ano_pedido_e_nunca_usa_filtro_nem_skip(
    tmp_path: Path, dataset: str
) -> None:
    funcao, fixture, chave, _ = FUNCOES[dataset]
    fake = _servidor_de_pagamentos()
    todas = _linhas(fixture)
    for ano in sorted({int(str(r[chave])[:4]) for r in todas}):
        out = _sync(fake, dataset, ano, tmp_path)
        esperadas = _do_ano(todas, chave, ano)
        assert out.status == "created" and out.rows == len(esperadas) > 0, ano
        assert out.pages == 1
        assert {str(r[chave])[:4] for r in read_rows(out.path)} == {str(ano)}
        assert out.path.read_bytes() == serialize_rows(DATASETS[dataset], esperadas)
    # o piso do ano é o primeiro trimestre (ou o mês de janeiro) e o resto é só $top
    assert all("$filter" not in u and "$skip" not in u for u in fake.urls)
    assert all("$orderby" not in u for u in fake.urls)
    assert f"{funcao}(" in fake.urls[0] and "$top=100000" in fake.urls[0]
    assert fake.skips == 0


def test_funcao_pede_o_piso_do_ano_no_formato_da_fonte(tmp_path: Path) -> None:
    fake = _servidor_de_pagamentos()
    _sync(fake, "pagamentos-estabelecimentos-uf", 2025, tmp_path)
    _sync(fake, "pagamentos-meios-mensal", 2025, tmp_path)
    assert "@trimestre='20251'" in fake.urls[0]
    assert "(trimestre=@trimestre)" in fake.urls[0]
    assert "@AnoMes='202501'" in fake.urls[1]
    assert "(AnoMes=@AnoMes)" in fake.urls[1]


def test_funcao_trimestre_em_texto_e_em_numero_dao_o_mesmo_ano(tmp_path: Path) -> None:
    """``Quantidadeetransacoesdecartoes`` devolve o trimestre como texto."""
    linhas = _linhas("pagamentos_cartoes_transacoes.json")
    assert isinstance(linhas[0]["trimestre"], str)
    out = _sync(
        _servidor_de_pagamentos(), "pagamentos-cartoes-transacoes", 2025, tmp_path
    )
    assert out.rows == len(_do_ano(linhas, "trimestre", 2025))


def test_funcao_ano_sem_dados_nao_cria_arquivo(tmp_path: Path) -> None:
    out = _sync(
        _servidor_de_pagamentos(), "pagamentos-estabelecimentos-uf", 2030, tmp_path
    )
    assert out.status == "empty" and not out.path.exists()


def test_funcao_resposta_que_chega_ao_limite_sem_passar_do_ano_e_truncada(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(odata_sync, "OLINDA_CONSULTA_MAXIMA", 40)
    linhas = _linhas("pagamentos_infrestada.json")
    fake = FakeOlinda(
        {"INFRESTADA": linhas}, funcoes={"INFRESTADA": Funcao("trimestre")}
    )
    # 2026 tem mais de 40 linhas e nenhuma de 2027: o corte pode ter levado linhas
    with pytest.raises(FetchError, match="truncada"):
        _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)
    assert not list(tmp_path.rglob("*.json"))


def test_funcao_no_limite_mas_com_ano_seguinte_na_resposta_esta_completa(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(odata_sync, "OLINDA_CONSULTA_MAXIMA", 200)
    linhas = _linhas("pagamentos_infrestada.json")
    fake = FakeOlinda(
        {"INFRESTADA": linhas}, funcoes={"INFRESTADA": Funcao("trimestre")}
    )
    do_ano = _do_ano(linhas, "trimestre", 2024)
    assert len(do_ano) < 200 < len(linhas)
    out = _sync(fake, "pagamentos-estabelecimentos-uf", 2024, tmp_path)
    assert out.rows == len(do_ano)


def test_funcao_que_devolve_antes_do_piso_e_erro(tmp_path: Path) -> None:
    class IgnoraOPiso(FakeOlinda):
        @staticmethod
        def _consultar_funcao(funcao, linhas, parametro, opcoes):  # type: ignore[no-untyped-def]
            return linhas

    linhas = _linhas("pagamentos_infrestada.json")
    fake = IgnoraOPiso(
        {"INFRESTADA": linhas}, funcoes={"INFRESTADA": Funcao("trimestre")}
    )
    with pytest.raises(FetchError, match="antes do piso"):
        _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)


def test_funcao_linha_sem_o_periodo_e_erro(tmp_path: Path) -> None:
    linhas = [{"trimestre": None, "UFEstabelecimento": "SP"}]
    fake = FakeOlinda(
        {"INFRESTADA": linhas},
        funcoes={"INFRESTADA": Funcao("trimestre", lambda v: "99999")},
    )
    with pytest.raises(FetchError, match="sem ano legível"):
        _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)


def test_funcao_nada_mudou_nao_grava_de_novo_e_mesmo_dia_nao_consulta(
    tmp_path: Path,
) -> None:
    fake = _servidor_de_pagamentos()
    primeira = _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)
    pedidos = fake.pedidos_de_dados()
    assert _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path).status == (
        "verified-today"
    )
    assert fake.pedidos_de_dados() == pedidos
    amanha = _sync(
        fake,
        "pagamentos-estabelecimentos-uf",
        2026,
        tmp_path,
        hoje=HOJE + dt.timedelta(days=1),
    )
    assert amanha.status == "unchanged" and amanha.path == primeira.path
    assert amanha.pages == 1 and fake.pedidos_de_dados() == pedidos + 1
    assert len(_versoes(tmp_path / "pagamentos-estabelecimentos-uf")) == 1


def test_funcao_revisao_do_trimestre_anterior_grava_versao_nova(tmp_path: Path) -> None:
    """O ano corrente é rebaixado inteiro: uma revisão retroativa aparece."""
    fake = _servidor_de_pagamentos()
    _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)
    linhas = fake.conjuntos["INFRESTADA"]
    alvo = next(r for r in linhas if str(r["trimestre"]).startswith("20261"))
    alvo["qtdEstabTotal"] += 7
    out = _sync(
        fake,
        "pagamentos-estabelecimentos-uf",
        2026,
        tmp_path,
        hoje=HOJE + dt.timedelta(days=1),
    )
    assert out.status == "updated"
    assert len(_versoes(tmp_path / "pagamentos-estabelecimentos-uf")) == 2


def test_funcao_verificada_cedo_demais_nao_congela(tmp_path: Path) -> None:
    spec = DATASETS["pagamentos-estabelecimentos-uf"]
    fake = _servidor_de_pagamentos()
    # coleta em fevereiro de 2026 do ano de 2025: dentro dos 200 dias
    cedo = _sync(
        fake,
        "pagamentos-estabelecimentos-uf",
        2025,
        tmp_path,
        hoje=dt.date(2026, 2, 10),
    )
    assert is_frozen(spec, 2025, cedo.path, dt.date(2026, 8, 1)) is None
    # coleta depois do prazo: congela
    tarde = _sync(
        fake,
        "pagamentos-estabelecimentos-uf",
        2025,
        tmp_path,
        hoje=dt.date(2026, 8, 1),
        force=True,
    )
    assert is_frozen(spec, 2025, tarde.path, dt.date(2026, 8, 2)) == "frozen"


def test_funcao_429_em_html_pausa_o_host_e_conclui(tmp_path: Path) -> None:
    fake = _servidor_de_pagamentos()
    fake.recusar_429 = 2
    relogio = Relogio()
    out = _sync(
        fake,
        "pagamentos-estabelecimentos-uf",
        2026,
        tmp_path,
        relogio=relogio,
        attempts=5,
    )
    assert out.status == "created"
    assert max(relogio.pausas) >= 30  # pausa do host depois do 429


def test_funcao_500_persistente_vira_erro_e_nao_deixa_arquivo(tmp_path: Path) -> None:
    fake = _servidor_de_pagamentos()
    fake.cair_no_pedido = 1
    with pytest.raises(RetryError):
        _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)
    assert not list(tmp_path.rglob("*.json"))


def test_funcao_500_preserva_o_arquivo_anterior(tmp_path: Path) -> None:
    fake = _servidor_de_pagamentos()
    primeira = _sync(fake, "pagamentos-estabelecimentos-uf", 2026, tmp_path)
    antes = primeira.path.read_bytes()
    fake.cair_no_pedido = 1
    fake._pedidos_de_dados = 0
    with pytest.raises(RetryError):
        _sync(
            fake,
            "pagamentos-estabelecimentos-uf",
            2026,
            tmp_path,
            hoje=HOJE + dt.timedelta(days=1),
        )
    assert primeira.path.read_bytes() == antes


def test_funcao_que_recusa_o_filtro_com_500_nunca_e_chamada_com_filtro(
    tmp_path: Path,
) -> None:
    """O servidor falso dá 500 a ``$filter``: o sync de todos os 12 só passa sem ele."""
    fake = _servidor_de_pagamentos()
    for dataset in FUNCOES:
        assert _sync(fake, dataset, 2025, tmp_path).rows > 0, dataset


# --- sicor: um pedido por mês ------------------------------------------------------

_MODELO_CUSTEIO = {
    "Municipio": "PANAMBI",
    "nomeProduto": '"BOVINOS"',
    "cdPrograma": "0001",
    "cdSubPrograma": "1",
    "cdFonteRecurso": "0201",
    "cdTipoSeguro": "9",
    "cdEstado": "24",
    "VlCusteio": 132500.0,
    "cdProduto": "1300",
    "codCadMu": "23300",
    "Atividade": "2",
    "cdModalidade": "26",
    "codIbge": "4313904",
    "AreaCusteio": 0.0,
}
CUSTEIO = "sicor-custeio-municipio-produto"


def _custeio(
    ano: int, mes: int, n: int = 3, valor: float = 100.0
) -> list[dict[str, Any]]:
    return [
        {
            **_MODELO_CUSTEIO,
            "AnoEmissao": str(ano),
            "MesEmissao": f"{mes:02d}",
            "cdProduto": str(1000 + i),
            "VlCusteio": valor + i,
        }
        for i in range(n)
    ]


def _sicor(*meses: tuple[int, int], n: int = 3) -> FakeOlinda:
    linhas = [r for (a, m) in meses for r in _custeio(a, m, n)]
    fake = FakeOlinda({"CusteioMunicipioProduto": linhas})
    fake.top_maximo = 100_000
    return fake


def _filtro(ano: int, mes: int) -> str:
    return f"AnoEmissao eq '{ano}' and MesEmissao eq '{mes:02d}'"


def test_sicor_pede_um_mes_por_vez_ate_o_mes_corrente(tmp_path: Path) -> None:
    fake = _sicor(*[(2026, m) for m in range(1, 12)])
    out = _sync(fake, CUSTEIO, 2026, tmp_path)
    assert out.status == "created" and out.rows == 33 and out.pages == 12
    assert fake.filtros == [_filtro(2026, m) for m in range(1, 13)]
    assert all("$top=100000" in u for u in fake.urls) and fake.skips == 0
    assert out.window_start == "2026-01"


def test_sicor_ano_fechado_pede_os_12_meses_e_o_ano_corrente_para_no_mes_de_hoje(
    tmp_path: Path,
) -> None:
    fake = _sicor((2025, 3))
    _sync(fake, CUSTEIO, 2025, tmp_path, hoje=dt.date(2026, 3, 10))
    assert fake.filtros == [_filtro(2025, m) for m in range(1, 13)]
    fake2 = _sicor((2026, 2))
    _sync(fake2, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 3, 10))
    assert fake2.filtros == [_filtro(2026, m) for m in (1, 2, 3)]


def test_sicor_o_arquivo_traz_so_o_ano_e_os_mesmos_bytes_de_qualquer_ordem(
    tmp_path: Path,
) -> None:
    fake = _sicor((2025, 1), (2025, 2), (2025, 12))
    out = _sync(fake, CUSTEIO, 2025, tmp_path, hoje=dt.date(2026, 1, 5))
    linhas = read_rows(out.path)
    assert len(linhas) == 9 and {r["AnoEmissao"] for r in linhas} == {"2025"}
    assert out.path.read_bytes() == serialize_rows(DATASETS[CUSTEIO], linhas[::-1])


def test_sicor_incremental_so_refaz_a_janela_de_tres_meses(tmp_path: Path) -> None:
    spec = DATASETS[CUSTEIO]
    assert spec.window_days == 92
    fake = _sicor(*[(2026, m) for m in range(1, 11)])
    _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 20))
    # a fonte revisa agosto e publica novembro; janeiro a maio não são pedidos de novo
    fake.conjuntos["CusteioMunicipioProduto"] = [
        *[
            r
            for r in fake.conjuntos["CusteioMunicipioProduto"]
            if r["MesEmissao"] != "08"
        ],
        *_custeio(2026, 8, valor=999.0),
        *_custeio(2026, 11),
    ]
    fake.filtros.clear()
    out = _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 11, 20))
    # último mês guardado: 2026-10; 1º de outubro menos 92 dias: 1º de julho
    assert out.status == "updated" and out.window_start == "2026-07"
    assert fake.filtros == [_filtro(2026, m) for m in range(7, 12)]
    linhas = read_rows(out.path)
    assert len(linhas) == 33
    assert {r["VlCusteio"] for r in linhas if r["MesEmissao"] == "08"} == {
        999.0,
        1000.0,
        1001.0,
    }
    # meses fora da janela ficam como estavam
    assert sum(1 for r in linhas if r["MesEmissao"] <= "06") == 18


def test_sicor_force_refaz_o_ano_inteiro(tmp_path: Path) -> None:
    fake = _sicor(*[(2026, m) for m in range(1, 11)])
    _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 20))
    fake.filtros.clear()
    out = _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 21), force=True)
    assert out.status == "unchanged" and out.window_start == "2026-01"
    assert fake.filtros == [_filtro(2026, m) for m in range(1, 11)]


def test_sicor_nada_mudou_nao_grava_versao_nova(tmp_path: Path) -> None:
    fake = _sicor(*[(2026, m) for m in range(1, 11)])
    primeira = _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 20))
    segunda = _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 21))
    assert segunda.status == "unchanged" and segunda.path == primeira.path
    assert len(_versoes(tmp_path / CUSTEIO)) == 1


def test_sicor_mes_com_o_limite_de_linhas_e_truncado(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(odata_sync, "OLINDA_CONSULTA_MAXIMA", 5)
    fake = _sicor((2025, 1))
    fake.top_maximo = None
    fake.conjuntos["CusteioMunicipioProduto"] = _custeio(2025, 1, n=9)
    with pytest.raises(FetchError, match="truncada"):
        _sync(fake, CUSTEIO, 2025, tmp_path, hoje=dt.date(2026, 1, 5))
    assert not list(tmp_path.rglob("*.json"))


def test_sicor_top_acima_do_maximo_da_fonte_daria_500(tmp_path: Path) -> None:
    """A fonte recusa ``$top`` acima de 100 mil (o 500 do plano de janeiro)."""
    fake = _sicor((2025, 1))
    _sync(fake, CUSTEIO, 2025, tmp_path, hoje=dt.date(2026, 1, 5))
    assert all(int(u.split("$top=")[1].split("&")[0]) <= 100_000 for u in fake.urls)


def test_sicor_500_num_mes_do_meio_nao_deixa_arquivo_e_mantem_o_anterior(
    tmp_path: Path,
) -> None:
    fake = _sicor(*[(2026, m) for m in range(1, 11)])
    primeira = _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 20))
    antes = primeira.path.read_bytes()
    fake._pedidos_de_dados = 0
    fake.cair_no_pedido = 3  # o 3º mês pedido (setembro) dá 500
    with pytest.raises(RetryError):
        _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 21))
    assert primeira.path.read_bytes() == antes
    assert not list((tmp_path / CUSTEIO).glob("*.tmp"))


def test_sicor_429_em_html_pausa_o_host_e_conclui(tmp_path: Path) -> None:
    fake = _sicor((2025, 1))
    fake.recusar_429 = 3
    relogio = Relogio()
    out = _sync(
        fake,
        CUSTEIO,
        2025,
        tmp_path,
        hoje=dt.date(2026, 1, 5),
        relogio=relogio,
        attempts=6,
    )
    assert out.status == "created" and out.rows == 3
    assert any(p >= 30 for p in relogio.pausas)


def test_sicor_janela_que_volta_vazia_nao_apaga_o_arquivo(tmp_path: Path) -> None:
    fake = _sicor(*[(2026, m) for m in range(1, 11)])
    primeira = _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 20))
    fake.conjuntos["CusteioMunicipioProduto"] = []
    with pytest.raises(FetchError, match="zero linhas"):
        _sync(fake, CUSTEIO, 2026, tmp_path, hoje=dt.date(2026, 10, 21))
    assert len(read_rows(primeira.path)) == 30
