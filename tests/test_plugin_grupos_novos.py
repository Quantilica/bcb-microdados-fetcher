"""``sync``/``check`` de agências, meios de pagamento e SICOR pelo plugin do host."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from quantilica.core.http import HostPolicy, HttpClient
from typer.testing import CliRunner

from bcb_microdados_fetcher.constants import OLINDA_HOST
from bcb_microdados_fetcher.odata_sync import read_rows
from bcb_microdados_fetcher.plugin import app, fetcher

from .olinda_fake import FakeOlinda, Funcao
from .test_odata_modos import _custeio

FIX = Path(__file__).parent / "fixtures" / "olinda"
HOJE = dt.date(2026, 12, 25)
GRUPOS = [
    "agencias",
    "pagamentos-estabelecimentos-uf",
    "sicor-custeio-municipio-produto",
]


def _linhas(nome: str) -> list[dict[str, Any]]:
    return json.loads((FIX / nome).read_text(encoding="utf-8"))["value"]


@pytest.fixture
def servidor(monkeypatch: pytest.MonkeyPatch) -> FakeOlinda:
    sicor = [r for m in range(1, 12) for r in _custeio(2026, m)]
    fake = FakeOlinda(
        {
            "Agencias": _linhas("agencias_amostra.json"),
            "INFRESTADA": _linhas("pagamentos_infrestada.json"),
            "CusteioMunicipioProduto": sicor,
        },
        funcoes={"INFRESTADA": Funcao("trimestre")},
    )
    fake.top_maximo = 100_000
    cliente = HttpClient(
        attempts=2,
        retry_base_delay=0.0,
        emulate_browser=True,
        transport=fake.transporte(),
        host_policies={OLINDA_HOST: HostPolicy(min_interval=0.0, max_concurrency=2)},
    )
    monkeypatch.setattr(fetcher, "client", cliente)
    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE)
    monkeypatch.setattr(fetcher, "_falhas_descoberta", {})
    monkeypatch.setattr(fetcher, "_odata_pulados", {})
    return fake


def _arquivos(saida: Path) -> list[str]:
    return sorted(
        p.relative_to(saida).as_posix()
        for p in saida.rglob("*.json")
        if "manifest" not in p.name
    )


def test_cli_sync_grava_um_arquivo_por_grupo_e_ano_com_dados(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    saida = tmp_path / "bruto"
    resumo = tmp_path / "resumo.json"
    resultado = CliRunner().invoke(
        app, ["sync", *GRUPOS, "-o", str(saida), "--summary-json", str(resumo)]
    )
    assert resultado.exit_code == 0, resultado.output
    arquivos = _arquivos(saida)
    assert "agencias/agencias_2026-12-23@20261225.json" in arquivos
    # INFRESTADA tem 2024 a 2026; os outros anos voltam vazios e não geram arquivo
    assert [a for a in arquivos if a.startswith("pagamentos-")] == [
        f"pagamentos-estabelecimentos-uf/pagamentos-estabelecimentos-uf_{ano}@20261225.json"
        for ano in (2024, 2025, 2026)
    ]
    assert [a for a in arquivos if a.startswith("sicor-")] == [
        "sicor-custeio-municipio-produto/sicor-custeio-municipio-produto_2026@20261225.json"
    ]
    assert servidor.skips == 0
    dados = json.loads(resumo.read_text())
    assert dados["exit_code"] == 0 and dados["errors"] == []
    assert dados["downloaded"] == len(arquivos)
    assert {i["reason"] for i in dados["skipped_items"]} == {"sem-linhas"}
    linhas = read_rows(saida / next(a for a in arquivos if a.startswith("sicor-")))
    assert len(linhas) == 33


def test_cli_apelidos_pagamentos_e_sicor_listam_os_grupos(
    servidor: FakeOlinda, tmp_path: Path
) -> None:
    plano = tmp_path / "plano.json"
    resultado = CliRunner().invoke(
        app, ["check", "pagamentos", "sicor", "-o", str(tmp_path), "--out", str(plano)]
    )
    assert resultado.exit_code == 0, resultado.output
    grupos = {i["dataset"] for i in json.loads(plano.read_text())["items"]}
    assert len([g for g in grupos if g.startswith("pagamentos-")]) == 12
    assert len([g for g in grupos if g.startswith("sicor-")]) == 3
    assert servidor.urls == []  # o check não faz requisição


def test_cli_segunda_execucao_no_dia_seguinte_nao_baixa_de_novo(
    servidor: FakeOlinda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    saida = tmp_path / "bruto"
    runner = CliRunner()
    assert runner.invoke(app, ["sync", *GRUPOS, "-o", str(saida)]).exit_code == 0
    antes = _arquivos(saida)
    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE + dt.timedelta(days=1))
    resumo = tmp_path / "resumo2.json"
    resultado = runner.invoke(
        app, ["sync", *GRUPOS, "-o", str(saida), "--summary-json", str(resumo)]
    )
    assert resultado.exit_code == 0, resultado.output
    assert _arquivos(saida) == antes  # nenhuma versão nova com o carimbo de amanhã
    dados = json.loads(resumo.read_text())
    assert dados["downloaded"] == 0
    assert {i["reason"] for i in dados["skipped_items"]} >= {"sem-mudanca"}


# --- agencias: o check e o sync do retrato diário -----------------------------------


def _plano(tmp_path: Path, saida: Path, nome: str = "plano.json") -> dict[str, Any]:
    plano = tmp_path / nome
    resultado = CliRunner().invoke(
        app, ["check", "agencias", "-o", str(saida), "--out", str(plano)]
    )
    assert resultado.exit_code == 0, resultado.output
    (item,) = json.loads(plano.read_text())["items"]
    return item


def test_cli_agencias_acumula_um_arquivo_por_posicao_e_o_check_nao_acusa_lacuna(
    servidor: FakeOlinda, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    saida = tmp_path / "bruto"
    runner = CliRunner()
    assert _plano(tmp_path, saida)["reason"] == "not-present"
    assert runner.invoke(app, ["sync", "agencias", "-o", str(saida)]).exit_code == 0
    # mesmo dia: verificado hoje, sem consulta
    item = _plano(tmp_path, saida, "p2.json")
    assert (item["action"], item["reason"]) == ("skip-up-to-date", "verificado-hoje")
    # três dias depois, a fonte já está em outra posição (24/12 a 27/12 ficaram sem
    # retrato): o check manda consultar e não fala em lacuna
    monkeypatch.setattr(fetcher, "hoje", lambda: HOJE + dt.timedelta(days=3))
    item = _plano(tmp_path, saida, "p3.json")
    assert (item["action"], item["reason"]) == ("download", "consulta-diaria")
    servidor.conjuntos["Agencias"] = [
        {**r, "Posicao": "28/12/2026"} for r in servidor.conjuntos["Agencias"]
    ]
    resumo = tmp_path / "resumo.json"
    resultado = runner.invoke(
        app, ["sync", "agencias", "-o", str(saida), "--summary-json", str(resumo)]
    )
    assert resultado.exit_code == 0, resultado.output
    assert json.loads(resumo.read_text())["errors"] == []
    assert [a for a in _arquivos(saida)] == [
        "agencias/agencias_2026-12-23@20261225.json",
        "agencias/agencias_2026-12-28@20261228.json",
    ]
