"""Download com data de geração anterior à da versão vigente é descartado."""

from __future__ import annotations

import datetime as dt
import zipfile
from pathlib import Path
from typing import Any

import httpx2
import pytest
from quantilica.cli.sdk import FetcherApp
from quantilica.core.http import HttpClient

from bcb_microdados_fetcher.geracao import (
    data_geracao,
    manter_geracao_vigente,
    versao_vigente_anterior,
)
from bcb_microdados_fetcher.plugin import fetcher


def _arquivo(pasta: Path, nome: str, geracao: str | None, corpo: str = "x") -> Path:
    cab = f"ESTBAN (Documento 4500)\nData de geracao dos dados: {geracao}\n"
    texto = (cab if geracao else "ESTBAN\n") + "#DATA_BASE;UF\n" + corpo + "\n"
    path = pasta / nome
    if nome.endswith(".zip"):
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("202307_ESTBAN_AG.CSV", texto.encode("latin-1"))
    else:
        path.write_bytes(texto.encode("latin-1"))
    Path(f"{path}.manifest.json").write_text("{}")
    return path


def test_data_geracao_de_zip_csv_e_sem_data(tmp_path: Path) -> None:
    assert data_geracao(_arquivo(tmp_path, "a@20260101.zip", "2024-03-21")) == (
        dt.date(2024, 3, 21)
    )
    assert data_geracao(_arquivo(tmp_path, "b@20260101.csv", "2023-10-24")) == (
        dt.date(2023, 10, 24)
    )
    assert data_geracao(_arquivo(tmp_path, "c@20260101.zip", None)) is None
    (tmp_path / "d@20260101.zip").write_bytes(b"PK\x03\x04quebrado")
    assert data_geracao(tmp_path / "d@20260101.zip") is None


def test_versao_vigente_anterior_pega_o_carimbo_mais_novo_abaixo(
    tmp_path: Path,
) -> None:
    _arquivo(tmp_path, "estban-agencia_2023-07@20230101.zip", "2023-01-01")
    meio = _arquivo(tmp_path, "estban-agencia_2023-07@20240322.zip", "2024-03-21")
    _arquivo(tmp_path, "estban-agencia_2023-08@20250101.zip", "2025-01-01")  # outro mês
    novo = _arquivo(tmp_path, "estban-agencia_2023-07@20261123.zip", "2023-10-16")
    assert versao_vigente_anterior(novo) == meio
    primeiro = tmp_path / "estban-agencia_2023-07@20230101.zip"
    assert versao_vigente_anterior(primeiro) is None


def test_geracao_anterior_e_descartada_e_o_sidecar_fica(tmp_path: Path) -> None:
    vigente = _arquivo(tmp_path, "estban-agencia_2023-06@20240201.zip", "2024-02-01")
    novo = _arquivo(tmp_path, "estban-agencia_2023-06@20261123.zip", "2023-10-16")
    assert manter_geracao_vigente(novo) == vigente
    assert not novo.exists()
    # o sidecar segue: é ele que dá o download por em dia nas próximas execuções
    assert Path(f"{novo}.manifest.json").exists()
    assert vigente.exists() and Path(f"{vigente}.manifest.json").exists()


@pytest.mark.parametrize(
    ("vigente", "novo"),
    [
        ("2024-02-01", "2024-02-01"),  # mesma geração (só mudou o formato)
        ("2024-02-01", "2024-03-01"),  # mais nova
        (None, "2023-10-16"),  # a vigente não tem data
        ("2024-02-01", None),  # a nova não tem data
    ],
)
def test_geracao_igual_nova_ou_sem_data_vale(
    tmp_path: Path, vigente: str | None, novo: str | None
) -> None:
    _arquivo(tmp_path, "estban-agencia_2023-06@20240201.csv", vigente)
    baixado = _arquivo(tmp_path, "estban-agencia_2023-06@20261123.zip", novo)
    assert manter_geracao_vigente(baixado) == baixado
    assert baixado.exists()


def test_primeiro_download_sem_versao_anterior_vale(tmp_path: Path) -> None:
    novo = _arquivo(tmp_path, "estban-agencia_2026-07@20261123.zip", "2026-11-03")
    assert manter_geracao_vigente(novo) == novo


def test_fetcher_descarta_o_download_regressivo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O ``_download_file`` do fetcher passa pelo descarte (HTTP trocado por stub)."""
    vigente = _arquivo(tmp_path, "estban-agencia_2023-06@20240201.zip", "2024-02-01")

    def baixa(self: Any, url: str, output: Path, *a: Any, **k: Any) -> Path:
        return _arquivo(output.parent, output.name, "2023-10-16")

    monkeypatch.setattr(FetcherApp, "_download_file", baixa)
    destino = tmp_path / "estban-agencia_2023-06@20261123.zip"
    assert fetcher._download_file("http://x/y.zip", destino) == vigente
    assert not destino.exists()

    saida = tmp_path / "estban-agencia_2023-05@20261123.zip"
    assert fetcher._download_file("http://x/z.zip", saida) == saida  # sem anterior


def test_geracao_antiga_servida_de_novo_nao_baixa_todo_dia(tmp_path: Path) -> None:
    """Fluxo real do core (transporte simulado, sem mock do download).

    O servidor segue servindo a geração antiga com o mesmo ``Last-Modified``. O
    primeiro download é descartado; o seguinte tem de ser dado por em dia pelo
    sidecar, sem outro GET.
    """
    vigente = _arquivo(tmp_path, "estban-agencia_2023-06@20240201.zip", "2024-02-01")
    antigo = _arquivo(tmp_path, "origem.zip", "2023-10-16")
    corpo = antigo.read_bytes()
    antigo.unlink()
    Path(f"{antigo}.manifest.json").unlink()
    gets: list[str] = []

    def servidor(request: httpx2.Request) -> httpx2.Response:
        cab = {
            "Last-Modified": "Mon, 23 Nov 2026 12:00:00 GMT",
            "Content-Type": "application/zip",
        }
        if request.method == "GET":
            gets.append(str(request.url))
            return httpx2.Response(200, content=corpo, headers=cab)
        return httpx2.Response(200, headers={**cab, "Content-Length": str(len(corpo))})

    cliente = HttpClient(transport=httpx2.MockTransport(servidor), attempts=1)
    destino = tmp_path / "estban-agencia_2023-06@20261123.zip"
    antes = fetcher.client
    fetcher.client = cliente
    try:
        assert fetcher._download_file("http://x/y.zip", destino) == vigente
        assert len(gets) == 1
        assert not destino.exists()
        for _ in range(2):  # "dias" seguintes: mesmo Last-Modified, mesmo tamanho
            fetcher._download_file("http://x/y.zip", destino)
        assert len(gets) == 1  # nenhum GET novo
        assert not destino.exists()  # e o arquivo descartado não volta
    finally:
        fetcher.client = antes
        cliente.close()


def _servidor_geracao_antiga(corpo: bytes, gets: list[str]) -> HttpClient:
    def servidor(request: httpx2.Request) -> httpx2.Response:
        cab = {
            "Last-Modified": "Mon, 23 Nov 2026 12:00:00 GMT",
            "Content-Type": "application/zip",
        }
        if request.method == "GET":
            gets.append(str(request.url))
            return httpx2.Response(200, content=corpo, headers=cab)
        return httpx2.Response(200, headers={**cab, "Content-Length": str(len(corpo))})

    return HttpClient(transport=httpx2.MockTransport(servidor), attempts=1)


_ENTRADA = {
    "id": "estban-agencia_2023-06",
    "base_id": "estban-agencia",
    "name": "ESTBAN agência (2023-06)",
    "url": "http://x/y.zip",
    "ext": "zip",
    "group": "estban-agencia",
    "year": 2023,
    "month": 6,
}


def test_check_diz_geracao_descartada_so_depois_do_descarte(tmp_path: Path) -> None:
    """Modo de plano: o ``check`` dá ao plano um motivo de política.

    Sem ele, quem reclassifica o plano por histórico trata o caminho do dia (que
    nunca teve versão) como novo e o ``sync --from-plan --force`` baixa todo dia.
    """
    pasta = tmp_path / "estban-agencia"
    pasta.mkdir()
    _arquivo(pasta, "estban-agencia_2023-06@20240201.zip", "2024-02-01")
    modelo = _arquivo(pasta, "origem.zip", "2023-10-16")
    corpo = modelo.read_bytes()
    modelo.unlink()
    Path(f"{modelo}.manifest.json").unlink()
    gets: list[str] = []
    cliente = _servidor_geracao_antiga(corpo, gets)
    antes = fetcher.client
    fetcher.client = cliente
    try:
        # antes de qualquer download: não há nada local do carimbo do dia
        item = fetcher.check_entry(dict(_ENTRADA), tmp_path)
        assert (item.action, item.reason) == ("download", "not-present")

        destino = Path(item.local_path)
        fetcher._download_file(_ENTRADA["url"], destino)  # baixa e descarta
        assert not destino.exists() and Path(f"{destino}.manifest.json").exists()

        item = fetcher.check_entry(dict(_ENTRADA), tmp_path)
        assert (item.action, item.reason) == ("skip-up-to-date", "geracao-descartada")
        assert item.local_exists  # o sidecar conta
        assert len(gets) == 1
    finally:
        fetcher.client = antes
        cliente.close()


def test_check_sem_versao_anterior_mantem_o_motivo_do_host(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sidecar sem arquivo e sem versão anterior (retenção comum) não é descarte."""
    pasta = tmp_path / "estban-agencia"
    pasta.mkdir()
    modelo = _arquivo(pasta, "origem.zip", "2023-10-16")
    corpo = modelo.read_bytes()
    modelo.unlink()
    Path(f"{modelo}.manifest.json").unlink()
    gets: list[str] = []
    cliente = _servidor_geracao_antiga(corpo, gets)
    antes = fetcher.client
    fetcher.client = cliente
    try:
        item = fetcher.check_entry(dict(_ENTRADA), tmp_path)
        destino = Path(item.local_path)
        fetcher._download_file(_ENTRADA["url"], destino)
        destino.unlink()  # retenção efêmera: só o sidecar
        item = fetcher.check_entry(dict(_ENTRADA), tmp_path)
        assert (item.action, item.reason) == ("skip-up-to-date", "manifest-fresh")
    finally:
        fetcher.client = antes
        cliente.close()


def _prepara_geracao(tmp_path: Path, geracao: str) -> bytes:
    pasta = tmp_path / "estban-agencia"
    pasta.mkdir()
    _arquivo(pasta, "estban-agencia_2023-06@20240201.zip", "2024-02-01")
    modelo = _arquivo(pasta, "origem.zip", geracao)
    corpo = modelo.read_bytes()
    modelo.unlink()
    Path(f"{modelo}.manifest.json").unlink()
    return corpo


def _sync_estban(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, corpo: bytes
) -> tuple[Any, dict[str, Any]]:
    import json

    from typer.testing import CliRunner

    from bcb_microdados_fetcher import catalog
    from bcb_microdados_fetcher.plugin import app

    monkeypatch.setattr(fetcher, "list_datasets", lambda _g: [dict(_ENTRADA)])
    # a descoberta fica desligada nos testes, e o host a contaria como falha
    monkeypatch.setattr(catalog, "_REPORT", catalog.DiscoveryReport())
    cliente = _servidor_geracao_antiga(corpo, [])
    monkeypatch.setattr(fetcher, "client", cliente)
    resumo = tmp_path / "summary.json"
    try:
        res = CliRunner().invoke(
            app,
            [
                "sync",
                "estban-agencia",
                "-o",
                str(tmp_path),
                "--summary-json",
                str(resumo),
            ],
        )
    finally:
        cliente.close()
    return res, json.loads(resumo.read_text(encoding="utf-8"))


def test_sync_geracao_antiga_vira_skipped_e_nao_erro(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpo = _prepara_geracao(tmp_path, "2023-10-16")
    res, dados = _sync_estban(tmp_path, monkeypatch, corpo)
    assert res.exit_code == 0, res.output
    assert dados["errors"] == [] and dados["failed"] == 0
    assert [(i["id"], i["reason"]) for i in dados["skipped_items"]] == [
        (_ENTRADA["id"], "geracao-descartada")
    ]
    assert dados["downloaded"] == 0


def test_sync_geracao_nova_baixa_sem_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpo = _prepara_geracao(tmp_path, "2025-01-01")
    res, dados = _sync_estban(tmp_path, monkeypatch, corpo)
    assert res.exit_code == 0, res.output
    assert dados["errors"] == [] and dados["skipped_items"] == []
    assert dados["downloaded"] == 1


def test_download_skip_reason_so_para_geracao_descartada(tmp_path: Path) -> None:
    vigente = tmp_path / "estban-agencia_2023-06@20240201.zip"
    assert fetcher.download_skip_reason(dict(_ENTRADA), vigente) is None
    with fetcher._descartados_lock:
        fetcher._descartados.add(vigente)
    assert fetcher.download_skip_reason(dict(_ENTRADA), vigente) == (
        "geracao-descartada"
    )
    assert fetcher.download_skip_reason(dict(_ENTRADA), vigente) is None
