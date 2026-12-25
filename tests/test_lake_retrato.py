"""Lake de ``agencias``: um retrato por data da posição, acumulado em ``ano=/mes=``.

O ``LakeWriter`` particiona pelo arquivo, nunca pelo valor da linha: o bruto traz um
arquivo por posição (``agencias_AAAA-MM-DD@<carimbo>.json``) e o conversor grava um
Parquet por arquivo, em ``ano=``/``mes=`` da data da posição. Sem rede.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import polars as pl
import pyarrow.parquet as pq
from quantilica.analytics.lake import check_dataset
from quantilica.core.lake import DatasetDescriptor

from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS
from bcb_microdados_fetcher.lake import contrato, converter
from bcb_microdados_fetcher.odata_sync import retrato_filename, serialize_rows

FIX = Path(__file__).parent / "fixtures" / "olinda" / "grupos_novos"
SPEC = OLINDA_ODATA_DATASETS["agencias"]
D = dt.date


def _base() -> list[dict[str, Any]]:
    return json.loads((FIX / "agencias.json").read_text(encoding="utf-8"))["value"]


def _grava(raw: Path, posicao: dt.date, coleta: dt.date, linhas=None) -> Path:  # type: ignore[no-untyped-def]
    """Grava o retrato da ``posicao`` (todas as linhas com a mesma data)."""
    dia = posicao.strftime("%d/%m/%Y")
    rows = [{**r, "Posicao": dia} for r in (linhas if linhas is not None else _base())]
    pasta = raw / "agencias"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / retrato_filename(SPEC, posicao, coleta)
    arquivo.write_bytes(serialize_rows(SPEC, rows))
    return arquivo


def _parquets(lake: Path) -> list[Path]:
    return sorted((lake / "bcb-microdados" / "agencias").rglob("*.parquet"))


def _converte(raw: Path, lake: Path, **kw: Any):  # type: ignore[no-untyped-def]
    return converter.convert(raw, lake, datasets=["agencias"], **kw)


def test_um_parquet_por_posicao_em_ano_mes_com_data_posicao_tipada(
    tmp_path: Path,
) -> None:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _grava(raw, D(2026, 12, 23), D(2026, 12, 25))
    res = _converte(raw, lake)
    assert res.errors == [] and res.converted == 1
    (arquivo,) = _parquets(lake)
    assert arquivo.relative_to(lake / "bcb-microdados" / "agencias").parts == (
        "ano=2026",
        "mes=12",
        "agencias_2026-12-23.parquet",
    )
    df = pl.read_parquet(arquivo)
    assert df.schema["data_posicao"] == pl.Date
    assert df["data_posicao"].null_count() == 0
    assert df["data_posicao"].unique().to_list() == [D(2026, 12, 23)]
    assert df.columns == [f.name for f in contrato("agencias").fields]
    assert pq.read_metadata(arquivo).num_rows == len(_base())
    descritor = DatasetDescriptor.load(lake / "bcb-microdados" / "agencias")
    assert descritor.partition_keys == ["ano", "mes"]
    assert not check_dataset(lake / "bcb-microdados" / "agencias")


def test_dia_novo_nao_reconverte_os_antigos(tmp_path: Path) -> None:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _grava(raw, D(2026, 12, 22), D(2026, 12, 24))
    _converte(raw, lake)
    (primeiro,) = _parquets(lake)
    marca = primeiro.stat().st_mtime_ns
    assert _converte(raw, lake).converted == 0  # nada novo: nada reconvertido
    _grava(raw, D(2026, 12, 23), D(2026, 12, 25))
    res = _converte(raw, lake)
    assert (res.converted, res.skipped, res.errors) == (1, 1, [])
    assert primeiro.stat().st_mtime_ns == marca
    assert [p.name for p in _parquets(lake)] == [
        "agencias_2026-12-22.parquet",
        "agencias_2026-12-23.parquet",
    ]
    todos = pl.read_parquet(_parquets(lake))
    assert todos["data_posicao"].n_unique() == 2
    assert todos.height == 2 * len(_base())


def test_virada_de_mes_e_de_ano_cria_as_particoes_novas(tmp_path: Path) -> None:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    for posicao, coleta in [
        (D(2026, 11, 30), D(2026, 12, 2)),
        (D(2026, 12, 31), D(2027, 1, 2)),
        (D(2027, 1, 1), D(2027, 1, 3)),
    ]:
        _grava(raw, posicao, coleta)
    res = _converte(raw, lake)
    assert res.errors == [] and res.converted == 3
    particoes = [
        p.relative_to(lake / "bcb-microdados" / "agencias").parent.as_posix()
        for p in _parquets(lake)
    ]
    assert particoes == ["ano=2026/mes=11", "ano=2026/mes=12", "ano=2027/mes=1"]
    assert not check_dataset(lake / "bcb-microdados" / "agencias")


def test_republicacao_da_mesma_posicao_reconverte_so_aquele_dia(
    tmp_path: Path,
) -> None:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _grava(raw, D(2026, 12, 22), D(2026, 12, 24))
    _grava(raw, D(2026, 12, 23), D(2026, 12, 25))
    _converte(raw, lake)
    antigo, dia = _parquets(lake)
    marca = antigo.stat().st_mtime_ns
    nova = {**_base()[0], "CnpjSequencial": "9999"}
    _grava(raw, D(2026, 12, 23), D(2026, 12, 26), [*_base(), nova])  # versão nova
    res = _converte(raw, lake)
    assert (res.converted, res.skipped, res.errors) == (1, 1, [])
    assert antigo.stat().st_mtime_ns == marca
    assert _parquets(lake) == [antigo, dia]  # a versão nova troca o Parquet do dia
    assert pq.read_metadata(dia).num_rows == len(_base()) + 1


def test_posicao_das_linhas_diferente_da_do_nome_falha_o_arquivo(
    tmp_path: Path,
) -> None:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    arquivo = _grava(raw, D(2026, 12, 23), D(2026, 12, 25))
    outro = arquivo.with_name(retrato_filename(SPEC, D(2026, 12, 24), D(2026, 12, 25)))
    arquivo.rename(outro)  # o nome diz 24/12 e as linhas dizem 23/12
    res = _converte(raw, lake)
    assert res.converted == 0 and len(res.errors) == 1
    assert "posição" in res.errors[0] and "24/12/2026" in res.errors[0]
    assert _parquets(lake) == []


def test_nome_antigo_do_ensaio_e_erro_visivel_e_nao_e_ignorado(tmp_path: Path) -> None:
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    antigo = raw / "agencias" / "agencias@20261225.json"
    antigo.parent.mkdir(parents=True)
    antigo.write_bytes(serialize_rows(SPEC, _base()))
    res = _converte(raw, lake)
    assert res.converted == 0 and len(res.errors) == 1
    assert "agencias_AAAA-MM-DD" in res.errors[0]
    # migrado (renomeado com a data da posição), converte
    antigo.rename(antigo.with_name("agencias_2026-12-23@20261225.json"))
    assert _converte(raw, lake).converted == 1


def test_inventario_so_vigentes_e_o_nome_antigo_fora(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    v1 = _grava(raw, D(2026, 12, 23), D(2026, 12, 25))
    v2 = _grava(raw, D(2026, 12, 23), D(2026, 12, 26))
    antigo = raw / "agencias" / "agencias@20261225.json"
    antigo.write_bytes(v1.read_bytes())
    por_arquivo = {p.path.name: p for p in converter.inventory(raw)}
    assert por_arquivo[v1.name].skip_reason == "superado"
    assert por_arquivo[v2.name].dataset == "agencias"
    assert por_arquivo[antigo.name].skip_reason == "nao_tabular"
