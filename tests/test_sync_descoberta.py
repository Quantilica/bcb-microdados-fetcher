"""Falha de descoberta de um grupo pedido vira erro do ``sync``, não saída 0."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pytest
from quantilica.cli import discovery
from quantilica.cli.sdk import FetcherApp
from typer.testing import CliRunner

from bcb_microdados_fetcher import catalog
from bcb_microdados_fetcher.constants import ESTBAN_IDENTIFICADOR
from bcb_microdados_fetcher.plugin import app, fetcher

from .test_discovery import _api, _api_listagem

runner = CliRunner()


@pytest.fixture(autouse=True)
def _download_simulado(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Sem rede: o download de cada entrada dá certo e anota o id."""
    baixados: list[str] = []

    def baixa(self: Any, entry: dict, output_dir: Path, **kw: Any) -> Path:
        baixados.append(entry["id"])
        return output_dir / entry["id"]

    monkeypatch.setattr(FetcherApp, "download_entry", baixa)
    return baixados


ESTBAN_ERROS = ["descoberta:estban-agencia", "descoberta:estban-municipio"]


def _descoberta(monkeypatch: pytest.MonkeyPatch, **kw: Any) -> None:
    monkeypatch.setattr(catalog, "_REPORT", catalog.discover(_api_listagem(**kw)))


def _sync(tmp_path: Path, *grupos: str):
    resumo = tmp_path / "resumo.json"
    saida = str(tmp_path / "bruto")
    res = runner.invoke(
        app, ["sync", *grupos, "-o", saida, "--summary-json", str(resumo)]
    )
    dados = json.loads(resumo.read_text()) if resumo.exists() else None
    return res, dados


def test_falha_de_descoberta_vai_ao_log_em_error(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    with caplog.at_level(logging.ERROR, logger="quantilica.cli.discovery"):
        discovery.list_group(fetcher, "estban", tolerant=False)
    registros = [r for r in caplog.records if r.levelno == logging.ERROR]
    # o apelido reúne os dois grupos da ESTBAN: uma falha por grupo
    assert len(registros) == 2
    assert {"grupo estban-agencia" in r.getMessage() for r in registros} == {
        True,
        False,
    }
    assert all("503" in r.getMessage() for r in registros)


def test_estban_fora_do_ar_sozinho_sai_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    res, resumo = _sync(tmp_path, "estban")
    assert res.exit_code == 1
    assert resumo is not None
    assert resumo["exit_code"] == 1
    assert [e["id"] for e in resumo["errors"]] == ESTBAN_ERROS
    for erro in resumo["errors"]:
        assert "conteudosite" in erro["message"] and "503" in erro["message"]


def test_estban_fora_do_ar_com_scr_baixando_sai_3(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    _download_simulado: list[str],
) -> None:
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    res, resumo = _sync(tmp_path, "scr", "estban")
    assert res.exit_code == 3
    assert _download_simulado  # o SCR baixou
    assert resumo is not None
    assert [e["id"] for e in resumo["errors"]] == ESTBAN_ERROS
    assert resumo["failed"] == 2
    assert resumo["total"] == resumo["succeeded"] + 2


def test_falha_so_vale_para_o_grupo_pedido(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    res, resumo = _sync(tmp_path, "cosif")  # o ESTBAN, fora do ar, não foi pedido
    assert res.exit_code == 0
    assert resumo is not None and resumo["errors"] == []


def test_apelido_do_grupo_tambem_conta(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _descoberta(monkeypatch, no_conteudo={"cosif"})
    res, resumo = _sync(tmp_path, "balancetes")
    assert res.exit_code == 1
    assert resumo is not None
    assert [e["id"] for e in resumo["errors"]] == ["descoberta:cosif"]


def test_pasta_vazia_valida_nao_quebra_o_sync(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _download_simulado: list[str]
) -> None:
    _descoberta(monkeypatch)  # 6 pastas do COSIF respondem vazio, as outras têm arquivo
    res, resumo = _sync(tmp_path, "cosif")
    assert res.exit_code == 0
    assert _download_simulado
    assert resumo is not None and resumo["errors"] == []


def test_grupo_inteiro_sem_arquivo_sai_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _descoberta(monkeypatch, todas_vazias=True)
    res, resumo = _sync(tmp_path, "estban")
    assert res.exit_code == 1
    assert resumo is not None
    assert [e["id"] for e in resumo["errors"]] == ESTBAN_ERROS


def test_descoberta_desligada_nao_deixa_estban_sair_0(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(catalog, "_REPORT", None)  # BCB_DISCOVER=0 nos testes
    res, resumo = _sync(tmp_path, "estban")
    assert res.exit_code == 1
    assert resumo is not None
    assert "descoberta desligada" in resumo["errors"][0]["message"]


def test_falha_nao_vaza_para_o_comando_seguinte(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    discovery.list_group(fetcher, "estban", tolerant=False)
    assert [i for i, _ in discovery.take_errors(fetcher)] == ESTBAN_ERROS
    assert discovery.take_errors(fetcher) == []


@pytest.mark.parametrize("comando", ["sync", "pipeline"])
@pytest.mark.parametrize("grupos", [("scr", "estban"), ("estban",)])
def test_dry_run_com_falha_de_descoberta_sai_1(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    comando: str,
    grupos: tuple[str, ...],
    _download_simulado: list[str],
) -> None:
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    resumo = tmp_path / "resumo.json"
    argv = [comando, *grupos, "-o", str(tmp_path), "--dry-run"]
    if comando == "pipeline":
        argv += ["--lake", str(tmp_path / "lake")]
    res = runner.invoke(app, [*argv, "--summary-json", str(resumo)])
    assert res.exit_code == 1
    assert not _download_simulado
    dados = json.loads(resumo.read_text())
    assert dados["status"] == "failed"
    assert [e["id"] for e in dados["errors"]] == ESTBAN_ERROS


def test_mensagem_do_erro_traz_todas_as_causas(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Seis pastas do COSIF falham: nenhuma causa é cortada da mensagem."""
    monkeypatch.setattr(catalog, "_REPORT", catalog.discover(_api()))
    res, resumo = _sync(tmp_path, "cosif")
    assert res.exit_code == 3
    assert resumo is not None
    (erro,) = resumo["errors"]
    causas = catalog.group_failures("cosif")
    assert len(causas) == 6
    discovery.list_group(fetcher, "cosif", tolerant=False)
    assert discovery.take_errors(fetcher) == [(erro["id"], "; ".join(causas))]


def test_check_com_falha_de_descoberta_sai_1_e_nao_grava_plano(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Modo de plano: sem isto o ``check`` saía 0 e o ``sync --from-plan`` também."""
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    # sem rede: se o check não abortar, o teste falha aqui em vez de pedir à fonte
    verificadas: list[str] = []
    monkeypatch.setattr(
        FetcherApp, "check_entry", lambda self, e, d: verificadas.append(e["id"])
    )
    plano = tmp_path / "plano.json"
    res = runner.invoke(
        app, ["check", "-o", str(tmp_path / "bruto"), "--out", str(plano)]
    )
    assert verificadas == []
    assert res.exit_code == 1
    assert not plano.exists()
    assert discovery.take_errors(fetcher) == []  # consumidas


def test_dois_processos_check_e_sync_from_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, _download_simulado: list[str]
) -> None:
    """``check --out`` (processo 1) e ``sync --from-plan`` (processo 2) sem falha."""
    from quantilica.cli.sdk import CheckPlanItem

    def verifica(self: Any, entry: dict, output_dir: Path) -> CheckPlanItem:
        return CheckPlanItem(
            dataset=entry["group"], id=entry["id"], url=entry["url"], partition=None,
            local_path=str(output_dir / entry["id"]), remote_etag=None,
            remote_last_modified=None, remote_size=None, local_exists=False,
            action="download", reason="not-present", entry=dict(entry),
        )  # fmt: skip

    monkeypatch.setattr(FetcherApp, "check_entry", verifica)
    _descoberta(monkeypatch)
    plano = tmp_path / "plano.json"
    res = runner.invoke(
        app, ["check", "estban", "-o", str(tmp_path), "--out", str(plano)]
    )
    assert res.exit_code == 0 and plano.exists()

    discovery.reset(fetcher)  # outro processo: estado novo
    monkeypatch.setattr(catalog, "_REPORT", None)
    res = runner.invoke(
        app, ["sync", "--from-plan", str(plano), "--force", "-o", str(tmp_path)]
    )
    assert res.exit_code == 0
    assert _download_simulado  # as entradas do plano baixaram


def test_check_so_olha_os_grupos_pedidos(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quantilica.cli.sdk import CheckPlan

    monkeypatch.setattr(
        FetcherApp,
        "check_datasets",
        lambda self, entries, output_dir, workers=4: CheckPlan(
            fetcher="bcb-microdados",
            output_dir=str(output_dir),
            generated_at="",
            items=[],
        ),
    )
    _descoberta(monkeypatch, no_conteudo={ESTBAN_IDENTIFICADOR})
    res = runner.invoke(app, ["check", "cosif", "-o", str(tmp_path)])
    assert res.exit_code == 0


def test_list_com_a_descoberta_desligada_avisa_dos_grupos_sem_catalogo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """O ``list`` não passa pelo gancho do host: o aviso vem do catálogo."""
    monkeypatch.setattr(catalog, "_REPORT", None)  # BCB_DISCOVER=0 nos testes
    avisos: set[str] = set()

    class Ouvinte(logging.Handler):
        # o host refaz os handlers da raiz (e tira o do caplog) ao abrir o comando
        def emit(self, record: logging.LogRecord) -> None:
            avisos.add(record.getMessage())

    ouvinte = Ouvinte(logging.WARNING)
    catalog.logger.addHandler(ouvinte)
    try:
        res = runner.invoke(app, ["list"])
    finally:
        catalog.logger.removeHandler(ouvinte)
    assert res.exit_code == 0, res.output
    assert len(avisos) == 3
    for grupo in ("estban-agencia", "estban-municipio", "cosif"):
        assert any(grupo in a and "BCB_DISCOVER" in a for a in avisos)
