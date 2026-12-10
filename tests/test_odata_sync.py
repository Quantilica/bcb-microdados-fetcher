"""Sync incremental dos conjuntos OData do Olinda (Focus e juros).

Servidor falso em cima do transporte do cliente HTTP, com as recusas reais da fonte
(``+`` no lugar de ``%20``, espaço depois da vírgula, ``HEAD`` 403, 429 em HTML) e
fixtures gravadas da API em 12/2026.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.exceptions import FetchError
from quantilica.core.http import HttpStatusError
from quantilica.core.manifests import read_manifest_sidecar
from quantilica.core.retry import RetryError

from bcb_microdados_fetcher.client import olinda_page_fetcher, olinda_url
from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS as DATASETS
from bcb_microdados_fetcher.odata_sync import (
    is_frozen,
    latest_version,
    read_rows,
    serialize_rows,
    sync_olinda_entry,
)

from .olinda_fake import FakeOlinda, Relogio, cliente

FIX = Path(__file__).parent / "fixtures" / "olinda"
SELIC = DATASETS["expectativas-selic"]
HOJE = dt.date(2026, 12, 7)


def _linhas(nome: str) -> list[dict[str, Any]]:
    return json.loads((FIX / nome).read_text(encoding="utf-8"))["value"]


@pytest.fixture
def selic() -> list[dict[str, Any]]:
    """192 linhas do Focus Selic de 2026-11-27 a 2026-12-04 (32 por data)."""
    return _linhas("focus_selic_2026.json")


def _sync(
    fake: FakeOlinda,
    spec: Any,
    ano: int | None,
    caminho: Path,
    *,
    hoje: dt.date = HOJE,
    page_size: int = 40,
    force: bool = False,
    relogio: Relogio | None = None,
    previous: Path | None = None,
):
    with cliente(fake, relogio) as http:
        return sync_olinda_entry(
            olinda_page_fetcher(http, spec.url),
            spec,
            ano,
            caminho,
            previous=previous,
            today=hoje,
            force=force,
            page_size=page_size,
        )


def _caminho(tmp_path: Path, dataset: str, ano: int | None = None) -> Path:
    spec = DATASETS[dataset]
    nome = dataset if ano is None else f"{dataset}_{ano}"
    return tmp_path / spec.group / f"{nome}.json"


# --- URL -----------------------------------------------------------------------------


def test_url_com_percent_encoding_que_a_fonte_aceita() -> None:
    url = olinda_url(
        "https://x/odata/Set",
        {
            "$filter": "Data ge '2026-01-01' and Data le '2026-12-31'",
            "$orderby": "Data, Indicador, DataReferencia",
            "$top": "20000",
        },
    )
    assert "+" not in url and ", " not in url and "%2C" not in url
    assert url == (
        "https://x/odata/Set?$filter=Data%20ge%20'2026-01-01'%20and%20Data%20le%20"
        "'2026-12-31'&$orderby=Data,Indicador,DataReferencia&$top=20000"
    )


# --- primeira coleta -----------------------------------------------------------------


def test_primeira_coleta_pagina_por_chave_e_grava_tudo(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    # 32 linhas por data e página de 40: páginas partem uma data no meio
    out = _sync(fake, SELIC, 2026, caminho, page_size=40)
    assert out.status == "created" and out.rows == out.fetched == len(selic) == 192
    assert out.pages >= 5
    assert fake.skips == 0  # nunca $skip
    assert fake.filtros[0] == "Data ge '2026-01-01' and Data le '2026-12-31'"
    assert all(f.endswith("and Data le '2026-12-31'") for f in fake.filtros)
    assert not any("HEAD" in u for u in fake.urls)
    # nenhuma linha repetida nem perdida entre as páginas
    gravado = read_rows(caminho)
    chave = lambda r: json.dumps(r, sort_keys=True)  # noqa: E731
    assert sorted(map(chave, gravado)) == sorted(map(chave, selic))
    assert caminho.read_bytes() == serialize_rows(SELIC, selic)
    assert not list(caminho.parent.glob("*.tmp"))


def test_manifesto_do_arquivo(tmp_path: Path, selic: list[dict[str, Any]]) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    _sync(fake, SELIC, 2026, caminho)
    manifesto = read_manifest_sidecar(caminho)
    assert manifesto is not None
    assert manifesto.dataset_id == "expectativas-selic" and manifesto.source_id
    assert manifesto.metadata["rows"] == 192
    assert manifesto.metadata["last_key"] == "2026-12-04"
    assert manifesto.metadata["verified_on"] == "2026-12-07"
    assert manifesto.content_sha256 == manifesto.sha256
    assert manifesto.normalizer == "olinda-rows-v1"
    assert manifesto.source_meta is not None
    assert manifesto.source_meta.modified_source == "coleta"  # a fonte não data nada
    assert manifesto.url.startswith(SELIC.url + "?")
    assert "+" not in manifesto.url


# --- incremental ---------------------------------------------------------------------


def test_incremental_so_pede_a_janela_e_troca_as_linhas_dela(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    ate_30 = [r for r in selic if r["Data"] <= "2026-11-30"]
    _sync(FakeOlinda({"ExpectativasMercadoSelic": ate_30}), SELIC, 2026, caminho)
    assert read_rows(caminho)[-1]["Data"] == "2026-11-30"

    # A fonte agora tem as datas novas, uma revisão dentro da janela e já não tem uma
    # linha antiga, fora dela: essa fica, o sync não consulta o que ficou para trás.
    revisada = [dict(r) for r in selic]
    revisada[0]["Mediana"] = 99.0  # 2026-11-27, dentro de 14 dias de 2026-11-30
    antiga = {**selic[0], "Data": "2026-03-02", "Reuniao": "R1/2026"}
    gravado = read_rows(caminho)
    caminho.write_bytes(serialize_rows(SELIC, [*gravado, antiga]))

    fake = FakeOlinda({"ExpectativasMercadoSelic": revisada})
    out = _sync(fake, SELIC, 2026, caminho, hoje=HOJE + dt.timedelta(days=1))
    assert out.status == "updated" and out.window_start == "2026-11-16"
    assert fake.filtros[0].startswith("Data ge '2026-11-16'")
    assert not any("2026-01-01" in f for f in fake.filtros)  # o ano não voltou todo
    final = read_rows(caminho)
    assert antiga in final  # fora da janela: intocada
    assert sum(r["Data"] == "2026-03-02" for r in final) == 1
    chave = lambda r: json.dumps(r, sort_keys=True)  # noqa: E731
    na_janela = [r for r in final if r["Data"] >= "2026-11-16"]
    assert sorted(map(chave, na_janela)) == sorted(map(chave, revisada))
    assert any(r["Mediana"] == 99.0 for r in final)  # revisão aplicada
    assert len(final) == len(selic) + 1  # sem duplicar nada


def test_sem_mudanca_nao_reescreve_o_arquivo(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    _sync(fake, SELIC, 2026, caminho)
    antes = caminho.stat()
    sha = read_manifest_sidecar(caminho).sha256  # type: ignore[union-attr]
    out = _sync(fake, SELIC, 2026, caminho, hoje=HOJE + dt.timedelta(days=1))
    assert out.status == "unchanged" and not out.changed
    assert caminho.stat().st_mtime_ns == antes.st_mtime_ns
    manifesto = read_manifest_sidecar(caminho)
    assert manifesto is not None and manifesto.sha256 == sha
    assert manifesto.metadata["verified_on"] == "2026-12-08"  # a verificação consta


def test_ordem_da_fonte_nao_muda_os_bytes(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    """A serialização é determinística: a mesma linhas, em qualquer ordem."""
    assert serialize_rows(SELIC, selic) == serialize_rows(SELIC, selic[::-1])


def test_verificado_hoje_nao_consulta(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    _sync(fake, SELIC, 2026, caminho)
    antes = len(fake.urls)
    assert _sync(fake, SELIC, 2026, caminho).status == "verified-today"
    assert len(fake.urls) == antes
    assert _sync(fake, SELIC, 2026, caminho, force=True).status == "unchanged"
    assert len(fake.urls) > antes  # --force ignora a verificação do dia


def test_ano_fechado_e_verificado_depois_da_janela_fica_congelado(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2025)
    dados = [{**r, "Data": r["Data"].replace("2026", "2025")} for r in selic]
    fake = FakeOlinda({"ExpectativasMercadoSelic": dados})
    # verificado logo depois do fim do ano: ainda dentro da janela de rebaixa
    _sync(fake, SELIC, 2025, caminho, hoje=dt.date(2026, 1, 3))
    assert is_frozen(SELIC, 2025, caminho, dt.date(2026, 1, 4)) is None
    assert _sync(fake, SELIC, 2025, caminho, hoje=dt.date(2026, 1, 4)).status in (
        "unchanged",
        "updated",
    )
    # verificado depois de 14 dias do fim do ano: congela
    _sync(fake, SELIC, 2025, caminho, hoje=dt.date(2026, 1, 20))
    pedidos = len(fake.urls)
    out = _sync(fake, SELIC, 2025, caminho, hoje=dt.date(2026, 6, 1))
    assert out.status == "frozen" and len(fake.urls) == pedidos
    # --force rebaixa mesmo assim
    assert _sync(
        fake, SELIC, 2025, caminho, hoje=dt.date(2026, 6, 1), force=True
    ).fetched


def test_sem_sidecar_nao_congela(tmp_path: Path, selic: list[dict[str, Any]]) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2020)
    caminho.parent.mkdir(parents=True)
    caminho.write_bytes(serialize_rows(SELIC, selic))
    assert is_frozen(SELIC, 2020, caminho, HOJE) is None


# --- guardas -------------------------------------------------------------------------


def test_janela_vazia_nao_apaga_o_arquivo(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    _sync(FakeOlinda({"ExpectativasMercadoSelic": selic}), SELIC, 2026, caminho)
    bytes_antes = caminho.read_bytes()
    vazio = FakeOlinda({"ExpectativasMercadoSelic": []})
    with pytest.raises(FetchError, match="zero linhas"):
        _sync(vazio, SELIC, 2026, caminho, hoje=HOJE + dt.timedelta(days=1))
    assert caminho.read_bytes() == bytes_antes
    assert not list(caminho.parent.glob("*.tmp"))


def test_resposta_muito_menor_e_recusada_e_force_aceita(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    _sync(FakeOlinda({"ExpectativasMercadoSelic": selic}), SELIC, 2026, caminho)
    metade = FakeOlinda({"ExpectativasMercadoSelic": selic[:96]})  # datas mais antigas
    amanha = HOJE + dt.timedelta(days=1)
    # janela de 14 dias antes da última data (2026-12-04): pega as 192 linhas
    with pytest.raises(FetchError, match="o arquivo foi mantido"):
        _sync(metade, SELIC, 2026, caminho, hoje=amanha)
    forcado = _sync(metade, SELIC, 2026, caminho, hoje=amanha, force=True)
    assert forcado.rows == 96


def test_ano_sem_dados_nao_cria_arquivo(tmp_path: Path) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2003)
    out = _sync(FakeOlinda({"ExpectativasMercadoSelic": []}), SELIC, 2003, caminho)
    assert out.status == "empty" and not caminho.exists()
    assert not caminho.with_name(caminho.name + ".manifest.json").exists()


def test_fonte_que_ignora_o_filtro_da_chave_e_erro(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    class Cega(FakeOlinda):
        @staticmethod
        def _consultar(linhas, opcoes):  # ignora $filter
            return linhas[: int(opcoes["$top"])]

    from quantilica.core.odata import ODataPaginationError

    with pytest.raises(ODataPaginationError):
        _sync(
            Cega({"ExpectativasMercadoSelic": selic}),
            SELIC,
            2026,
            _caminho(tmp_path, "expectativas-selic", 2026),
        )


# --- interrupção e retomada ----------------------------------------------------------


def test_interrupcao_no_meio_da_paginacao_nao_deixa_arquivo_e_retoma(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.cair_no_pedido = 3  # as duas primeiras páginas vêm, depois 500
    with pytest.raises((HttpStatusError, RetryError)):
        _sync(fake, SELIC, 2026, caminho)
    assert not caminho.exists()
    assert not list(caminho.parent.glob("*"))  # nem temporário, nem sidecar

    fake.cair_no_pedido = None
    out = _sync(fake, SELIC, 2026, caminho)
    assert out.status == "created" and out.rows == 192
    assert len(read_rows(caminho)) == len(
        {json.dumps(r, sort_keys=True) for r in read_rows(caminho)}
    )


def test_interrupcao_mantem_o_arquivo_anterior(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    ate_30 = [r for r in selic if r["Data"] <= "2026-11-30"]
    _sync(FakeOlinda({"ExpectativasMercadoSelic": ate_30}), SELIC, 2026, caminho)
    anterior = caminho.read_bytes()
    sidecar = caminho.with_name(caminho.name + ".manifest.json").read_bytes()
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.cair_no_pedido = 2
    with pytest.raises((HttpStatusError, RetryError)):
        _sync(
            fake, SELIC, 2026, caminho, hoje=HOJE + dt.timedelta(days=1), page_size=40
        )
    assert caminho.read_bytes() == anterior
    assert caminho.with_name(caminho.name + ".manifest.json").read_bytes() == sidecar
    fake.cair_no_pedido = None
    out = _sync(fake, SELIC, 2026, caminho, hoje=HOJE + dt.timedelta(days=1))
    assert out.rows == 192


# --- limite de taxa (429) ------------------------------------------------------------


def test_429_em_html_pausa_o_host_e_a_coleta_conclui(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.recusar_429 = 2  # duas recusas em HTML, sem Retry-After
    relogio = Relogio()
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    out = _sync(fake, SELIC, 2026, caminho, relogio=relogio)
    assert out.status == "created" and out.rows == 192
    pausas = [p for p in relogio.pausas if p >= 1]
    assert pausas[:2] == [30.0, 60.0]  # backoff_base e o dobro


def test_429_com_retry_after_obedece_o_servidor(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.recusar_429 = 1
    fake.cabecalhos_429 = {"Retry-After": "7"}
    relogio = Relogio()
    _sync(
        fake,
        SELIC,
        2026,
        _caminho(tmp_path, "expectativas-selic", 2026),
        relogio=relogio,
    )
    assert 7.0 in relogio.pausas


def test_429_sem_fim_vira_erro_sem_arquivo(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.recusar_429 = 999
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    with pytest.raises(RetryError) as erro:
        _sync(fake, SELIC, 2026, caminho)
    assert isinstance(erro.value.__cause__, HttpStatusError)
    assert erro.value.__cause__.status_code == 429
    assert not caminho.exists()


def test_pacing_de_um_pedido_por_segundo_no_host(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    relogio = Relogio()
    _sync(
        fake,
        SELIC,
        2026,
        _caminho(tmp_path, "expectativas-selic", 2026),
        relogio=relogio,
    )
    pedidos = fake.pedidos_de_dados()
    assert pedidos >= 5
    assert sum(relogio.pausas) == pytest.approx(pedidos - 1, abs=0.5)


# --- outros conjuntos ----------------------------------------------------------------


def test_top5_selic_tem_colunas_em_minusculas_na_ordem_natural(
    tmp_path: Path,
) -> None:
    spec = DATASETS["expectativas-top5-selic"]
    dados = _linhas("focus_top5_selic_2026.json")
    fake = FakeOlinda({"ExpectativasMercadoTop5Selic": dados})
    caminho = _caminho(tmp_path, "expectativas-top5-selic", 2026)
    out = _sync(fake, spec, 2026, caminho, page_size=40)
    assert out.rows == len(dados) == 128
    assert "$orderby=Data,indicador,reuniao,tipoCalculo" in fake.urls[0]


def test_juros_diaria_pagina_pela_janela_de_inicio(tmp_path: Path) -> None:
    spec = DATASETS["juros-diaria"]
    dados = _linhas("juros-diaria_2026.json")
    fake = FakeOlinda({"ConsultaUnificada": dados})
    caminho = _caminho(tmp_path, "juros-diaria", 2026)
    out = _sync(fake, spec, 2026, caminho, page_size=50)  # uma janela tem 45 linhas
    assert out.rows == 90
    assert (
        fake.filtros[0]
        == "InicioPeriodo ge '2026-01-01' and InicioPeriodo le '2026-12-31'"
    )
    assert "$orderby=InicioPeriodo,FimPeriodo,codigoSegmento" in fake.urls[0]


def test_juros_mensal_rebaixa_o_ano_inteiro(tmp_path: Path) -> None:
    spec = DATASETS["juros-mensal"]
    dados = _linhas("juros-mensal_2026.json")
    fake = FakeOlinda({"TaxasJurosMensalPorMes": dados})
    caminho = _caminho(tmp_path, "juros-mensal", 2026)
    assert _sync(fake, spec, 2026, caminho, page_size=40).rows == 38
    fake.filtros.clear()
    _sync(fake, spec, 2026, caminho, hoje=HOJE + dt.timedelta(days=1), page_size=40)
    assert (
        fake.filtros[0] == "anoMes ge '2026-01' and anoMes le '2026-12'"
    )  # sem janela


def test_dimensao_e_uma_consulta_so_e_nao_muda_sem_motivo(tmp_path: Path) -> None:
    spec = DATASETS["juros-parametros-consulta"]
    dados = _linhas("juros-parametros-consulta.json")
    fake = FakeOlinda({"ParametrosConsulta": dados})
    caminho = _caminho(tmp_path, "juros-parametros-consulta")
    out = _sync(fake, spec, None, caminho)
    assert out.status == "created" and out.rows == 29 and fake.pedidos_de_dados() == 1
    assert "$filter" not in fake.urls[0]
    outro_dia = _sync(fake, spec, None, caminho, hoje=HOJE + dt.timedelta(days=1))
    assert outro_dia.status == "unchanged"
    fake.conjuntos["ParametrosConsulta"].append(
        {**dados[0], "codigoModalidade": "999999"}
    )
    mudou = _sync(fake, spec, None, caminho, hoje=HOJE + dt.timedelta(days=2))
    assert mudou.status == "updated" and mudou.rows == 30


def test_dimensao_no_limite_da_consulta_e_resposta_truncada(tmp_path: Path) -> None:
    spec = DATASETS["juros-consulta-datas"]
    cheio = [
        {"inicioPeriodo": "2012-01-01", "fimPeriodo": str(i), "tipoModalidade": "D"}
        for i in range(100_000)
    ]
    with pytest.raises(FetchError, match="truncada"):
        _sync(
            FakeOlinda({"ConsultaDatas": cheio}),
            spec,
            None,
            _caminho(tmp_path, "juros-consulta-datas"),
        )


def test_entrada_com_data_exige_o_ano(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="exige o ano"):
        _sync(
            FakeOlinda({"ExpectativasMercadoSelic": []}),
            SELIC,
            None,
            _caminho(tmp_path, "expectativas-selic"),
        )


# --- página de bloqueio com 200 ---------------------------------------------------


def test_pagina_de_bloqueio_com_200_nao_vira_dado(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    """Um 'Request Rejected' em HTML (200) não vira arquivo nem página vazia."""
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.bloquear_200 = 99
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    with pytest.raises(FetchError, match="Invalid JSON"):
        _sync(fake, SELIC, 2026, caminho)
    assert not caminho.exists() and not list(caminho.parent.glob("*"))


def test_bloqueio_preserva_o_arquivo_anterior(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    ate_30 = [r for r in selic if r["Data"] <= "2026-11-30"]
    _sync(FakeOlinda({"ExpectativasMercadoSelic": ate_30}), SELIC, 2026, caminho)
    anterior = caminho.read_bytes()
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    fake.bloquear_200 = 99
    with pytest.raises(FetchError, match="Invalid JSON"):
        _sync(fake, SELIC, 2026, caminho, hoje=HOJE + dt.timedelta(days=1))
    assert caminho.read_bytes() == anterior


def test_resposta_json_sem_value_e_erro_e_nao_pagina_vazia(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    from quantilica.core.odata import ODataPaginationError

    class SemValue(FakeOlinda):
        def _responder(self, request):  # type: ignore[no-untyped-def]
            import httpx2

            return httpx2.Response(200, json={"codigo": 500, "mensagem": "falha"})

    with pytest.raises(ODataPaginationError, match="sem lista"):
        _sync(
            SemValue({"ExpectativasMercadoSelic": selic}),
            SELIC,
            2026,
            _caminho(tmp_path, "expectativas-selic", 2026),
        )


def test_arquivo_local_ilegivel_e_recoletado_em_vez_de_travar(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    caminho = _caminho(tmp_path, "expectativas-selic", 2026)
    caminho.parent.mkdir(parents=True)
    caminho.write_bytes(b'{"value":[\n{"Indicador":"Selic","Data":"2026-0')  # truncado
    out = _sync(FakeOlinda({"ExpectativasMercadoSelic": selic}), SELIC, 2026, caminho)
    assert out.status == "created" and out.rows == 192
    assert out.window_start == "2026-01-01"
    assert len(read_rows(caminho)) == 192


# --- versões com carimbo -------------------------------------------------------------


def _versao(tmp_path: Path, carimbo: str, ano: int = 2026) -> Path:
    pasta = tmp_path / "expectativas-selic"
    return pasta / f"expectativas-selic_{ano}@{carimbo}.json"


def test_latest_version_acha_a_mais_nova_do_mesmo_arquivo(tmp_path: Path) -> None:
    hoje = _versao(tmp_path, "20261209")
    assert latest_version(hoje) is None  # pasta ainda não existe
    hoje.parent.mkdir()
    assert latest_version(hoje) is None
    for nome in (
        "expectativas-selic_2026@20261201.json",
        "expectativas-selic_2026@20261205.json",
        "expectativas-selic_2026@20261205.json.manifest.json",  # sidecar
        "expectativas-selic_2026@20261207.json.tmp",  # gravação interrompida
        "expectativas-selic_2025@20261208.json",  # outro ano
        "expectativas-selic_2026@20261208.csv",  # outra extensão
    ):
        (hoje.parent / nome).write_text("{}")
    assert latest_version(hoje) == hoje.parent / "expectativas-selic_2026@20261205.json"
    # o próprio caminho de hoje, se existe, é a mais nova
    hoje.write_text("{}")
    assert latest_version(hoje) == hoje


def test_sem_mudanca_mantem_a_versao_vigente_e_nao_grava_a_de_hoje(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    vigente = _versao(tmp_path, "20261207")
    _sync(fake, SELIC, 2026, vigente)
    hoje = _versao(tmp_path, "20261208")
    out = _sync(
        fake,
        SELIC,
        2026,
        hoje,
        hoje=dt.date(2026, 12, 8),
        previous=latest_version(hoje),
    )
    assert out.status == "unchanged" and out.path == vigente
    assert not hoje.exists()
    # a verificação do dia fica registrada no sidecar da vigente
    manifesto = read_manifest_sidecar(vigente)
    assert manifesto is not None and manifesto.metadata["verified_on"] == "2026-12-08"


def test_mudanca_grava_a_versao_de_hoje_e_deixa_a_anterior_intacta(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    vigente = _versao(tmp_path, "20261207")
    _sync(fake, SELIC, 2026, vigente)
    antes = vigente.read_bytes()
    fake.conjuntos["ExpectativasMercadoSelic"][-1]["Mediana"] = 1.23
    hoje = _versao(tmp_path, "20261208")
    out = _sync(
        fake,
        SELIC,
        2026,
        hoje,
        hoje=dt.date(2026, 12, 8),
        previous=latest_version(hoje),
    )
    assert out.status == "updated" and out.path == hoje
    assert vigente.read_bytes() == antes  # a versão anterior é acervo
    assert b"1.23" in hoje.read_bytes() and b"1.23" not in antes
    assert out.rows == 192  # parte das linhas da vigente, não do zero
    assert latest_version(hoje) == hoje


def test_verificado_hoje_olha_a_versao_vigente(
    tmp_path: Path, selic: list[dict[str, Any]]
) -> None:
    fake = FakeOlinda({"ExpectativasMercadoSelic": selic})
    vigente = _versao(tmp_path, "20261207")
    _sync(fake, SELIC, 2026, vigente)
    pedidos = len(fake.urls)
    # segunda execução no mesmo dia da verificação: nada a consultar
    out = _sync(fake, SELIC, 2026, _versao(tmp_path, "20261207"), previous=vigente)
    assert out.status == "verified-today" and out.path == vigente
    assert len(fake.urls) == pedidos
