"""``sync``/``check`` dos conjuntos do Focus e dos juros pelo plugin do host."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.http import HostPolicy, HttpClient
from typer.testing import CliRunner

from bcb_microdados_fetcher.catalog import list_datasets
from bcb_microdados_fetcher.constants import OLINDA_HOST, OLINDA_ODATA_DATASETS
from bcb_microdados_fetcher.odata_sync import read_rows
from bcb_microdados_fetcher.plugin import app, fetcher

from .olinda_fake import FakeOlinda

FIX = Path(__file__).parent / "fixtures" / "olinda"
HOJE = dt.date(2026, 12, 7)


def _linhas(nome: str) -> list[dict[str, Any]]:
    return json.loads((FIX / nome).read_text(encoding="utf-8"))["value"]


def _juros_fake() -> FakeOlinda:
    return FakeOlinda(
        {
            "TaxasJurosMensalPorMes": _linhas("juros-mensal_2026.json"),
            "ConsultaUnificada": _linhas("juros-diaria_2026.json"),
            "ParametrosConsulta": _linhas("juros-parametros-consulta.json"),
            "ConsultaDatas": _linhas("juros-consulta-datas.json"),
        }
    )


@pytest.fixture
def servidor(monkeypatch: pytest.MonkeyPatch) -> FakeOlinda:
    """O app com cliente de transporte simulado, sem pausa de ritmo, em 2026-12-07."""
    fake = _juros_fake()
    sem_pausa = {OLINDA_HOST: HostPolicy(min_interval=0.0, max_concurrency=2)}
    cliente = HttpClient(
        attempts=2,
        retry_base_delay=0.0,
        emulate_browser=True,
        transport=fake.transporte(),
        host_policies=sem_pausa,
    )
    monkeypatch.setattr(fetcher, "client", cliente)
    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE)
    # o app é um só no processo: falhas de descoberta de testes de outros grupos
    monkeypatch.setattr(fetcher, "_falhas_descoberta", {})
    monkeypatch.setattr(fetcher, "_odata_pulados", {})
    return fake


def _entrada(grupo: str, id_: str) -> dict[str, Any]:
    (entrada,) = [e for e in list_datasets(grupo) if e["id"] == id_]
    return entrada


def test_cliente_do_app_leva_a_politica_do_olinda() -> None:
    politica = fetcher.client.host_policies[OLINDA_HOST]
    assert politica.min_interval == 1.0
    assert politica.max_concurrency == 2
    assert politica.backoff_base == 30.0 and politica.backoff_max == 300.0
    assert politica.breaker_threshold == 0


def test_check_nao_faz_requisicao_e_diz_o_que_baixar(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    entrada = _entrada("juros", "juros-diaria_2026")
    item = fetcher.check_entry(entrada, tmp_path)
    assert (item.action, item.reason) == ("download", "not-present")
    assert item.local_path == str(
        tmp_path / "juros-diaria" / "juros-diaria_2026@20261207.json"
    )
    assert item.remote_etag is None and not item.local_exists
    assert servidor.urls == []  # sem HEAD (a fonte dá 403) e sem GET

    fetcher.download_entry(entrada, tmp_path)
    item = fetcher.check_entry(entrada, tmp_path)
    assert (item.action, item.reason) == ("skip-up-to-date", "verificado-hoje")
    assert item.local_exists


def test_check_de_ano_fechado_e_janela_de_rebaixa(
    servidor: FakeOlinda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _entrada("juros", "juros-diaria_2025")
    monkeypatch.setattr(fetcher, "hoje", lambda: dt.date(2026, 1, 3))
    servidor.conjuntos["ConsultaUnificada"] = [
        {**r, "InicioPeriodo": r["InicioPeriodo"].replace("2026", "2025")}
        for r in _linhas("juros-diaria_2026.json")
    ]
    caminho = fetcher.download_entry(entrada, tmp_path)
    assert caminho == tmp_path / "juros-diaria" / "juros-diaria_2025@20260103.json"
    assert caminho.exists()
    monkeypatch.setattr(fetcher, "hoje", lambda: dt.date(2026, 1, 5))
    assert fetcher.check_entry(entrada, tmp_path).reason == "janela-de-rebaixa"
    fetcher.download_entry(entrada, tmp_path)  # verificado dentro da janela
    monkeypatch.setattr(fetcher, "hoje", lambda: dt.date(2026, 1, 20))
    fetcher.download_entry(entrada, tmp_path)  # verificado depois dela
    monkeypatch.setattr(fetcher, "hoje", lambda: dt.date(2026, 6, 1))
    item = fetcher.check_entry(entrada, tmp_path)
    assert (item.action, item.reason) == ("skip-up-to-date", "ano-congelado")


def test_download_entry_dry_run_so_calcula_o_caminho(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    entrada = _entrada("juros", "juros-mensal_2026")
    caminho = fetcher.download_entry(entrada, tmp_path, dry_run=True)
    assert caminho == tmp_path / "juros-mensal" / "juros-mensal_2026@20261207.json"
    assert not caminho.exists() and servidor.urls == []


def test_download_entry_grava_e_o_motivo_de_pulo_so_vale_sem_mudanca(
    servidor: FakeOlinda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _entrada("juros", "juros-mensal_2026")
    caminho = fetcher.download_entry(entrada, tmp_path)
    assert len(read_rows(caminho)) == 38
    assert fetcher.download_skip_reason(entrada, caminho) is None  # baixou

    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE + dt.timedelta(days=1))
    fetcher.download_entry(entrada, tmp_path)
    assert fetcher.download_skip_reason(entrada, caminho) == "sem-mudanca"
    assert fetcher.download_skip_reason(entrada, caminho) is None  # consumido

    fetcher.download_entry(entrada, tmp_path)  # já verificado neste dia
    assert fetcher.download_skip_reason(entrada, caminho) == "verificado-hoje"


def test_ano_sem_dados_vira_pulo_e_nao_erro(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    entrada = _entrada("juros", "juros-mensal_2013")
    caminho = fetcher.download_entry(entrada, tmp_path)
    assert not caminho.exists()
    assert fetcher.download_skip_reason(entrada, caminho) == "sem-linhas"


def test_cli_sync_do_grupo_juros_grava_um_arquivo_por_conjunto_e_ano(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    saida = tmp_path / "bruto"
    resumo = tmp_path / "resumo.json"
    resultado = CliRunner().invoke(
        app, ["sync", "juros", "-o", str(saida), "--summary-json", str(resumo)]
    )
    assert resultado.exit_code == 0, resultado.output
    arquivos = sorted(
        p.relative_to(saida).as_posix()
        for p in saida.rglob("*.json")
        if "manifest" not in p.name
    )
    assert arquivos == [
        "juros-consulta-datas/juros-consulta-datas@20261207.json",
        "juros-diaria/juros-diaria_2026@20261207.json",
        "juros-mensal/juros-mensal_2026@20261207.json",
        "juros-parametros-consulta/juros-parametros-consulta@20261207.json",
    ]
    assert servidor.skips == 0
    assert not any(u for u in servidor.urls if "+" in u.split("?")[-1])
    dados = json.loads(resumo.read_text())
    assert dados["exit_code"] == 0 and dados["errors"] == []
    # os quatro arquivos gravados contam como baixados e somam bytes; os demais anos
    # do catálogo, que cresce com o calendário, saem como pulados com o motivo
    assert dados["downloaded"] == 4 and dados["bytes_downloaded"] > 0
    motivos = {item["reason"] for item in dados["skipped_items"]}
    sem_linhas = len(list_datasets("juros")) - 4
    assert motivos == {"sem-linhas"} and len(dados["skipped_items"]) == sem_linhas


def test_cli_segunda_execucao_nao_consulta_nada(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    saida = tmp_path / "bruto"
    runner = CliRunner()
    assert runner.invoke(app, ["sync", "juros", "-o", str(saida)]).exit_code == 0
    pedidos = len(servidor.urls)
    plano = tmp_path / "plano.json"
    resultado = runner.invoke(
        app, ["check", "juros", "-o", str(saida), "--out", str(plano)]
    )
    assert resultado.exit_code == 0, resultado.output
    itens = json.loads(plano.read_text())["items"]
    com_arquivo = [i for i in itens if i["local_exists"]]
    assert {i["action"] for i in com_arquivo} == {"skip-up-to-date"}
    assert len(servidor.urls) == pedidos  # o check não fez requisição nenhuma


def test_mudanca_grava_versao_nova_e_guarda_a_anterior(
    servidor: FakeOlinda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entrada = _entrada("juros-mensal", "juros-mensal_2026")
    primeira = fetcher.download_entry(entrada, tmp_path)
    assert primeira.name == "juros-mensal_2026@20261207.json"

    # dia seguinte, a fonte revisou uma linha: versão nova com o carimbo do dia
    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE + dt.timedelta(days=1))
    linhas = _linhas("juros-mensal_2026.json")
    linhas[0] = {**linhas[0], "TaxaJurosAoMes": 99.0}
    servidor.conjuntos["TaxasJurosMensalPorMes"] = linhas
    segunda = fetcher.download_entry(entrada, tmp_path)
    assert segunda.name == "juros-mensal_2026@20261208.json"
    assert primeira.exists() and segunda.exists()  # a versão antiga é acervo
    assert fetcher.download_skip_reason(entrada, segunda) is None

    # dia seguinte sem mudança: nenhum arquivo novo, o vigente é o de ontem
    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE + dt.timedelta(days=2))
    item = fetcher.check_entry(entrada, tmp_path)
    assert item.local_path == str(segunda)
    vigente = fetcher.download_entry(entrada, tmp_path)
    assert vigente == segunda
    assert fetcher.download_skip_reason(entrada, vigente) == "sem-mudanca"
    arquivos = sorted(
        p.name for p in segunda.parent.glob("*.json") if "manifest" not in p.name
    )
    assert arquivos == [primeira.name, segunda.name]


def test_novos_grupos_nao_mexem_nos_antigos() -> None:
    assert [e["id"] for e in list_datasets("pix")][:1] == [
        "pix-municipio-transacoes_2020-11"
    ]
    assert set(OLINDA_ODATA_DATASETS).isdisjoint(
        {"scr", "cosif", "pix-municipio-transacoes"}
    )
