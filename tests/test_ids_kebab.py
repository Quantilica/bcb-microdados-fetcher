"""Um nome só em estban, scr, pix e scr-sub-regiao (e nenhum legado).

Grupo do catálogo, pasta do bruto, dataset do lake, página dos dados e prefixo do
arquivo são o mesmo id em kebab. Os ids antigos e os apelidos com sublinhado não
valem mais.
"""

from __future__ import annotations

import datetime as dt
import zipfile
from pathlib import Path

import pytest

identifiers = pytest.importorskip("quantilica.core.identifiers")

from quantilica.core.lake import file_key  # noqa: E402

from bcb_microdados_fetcher import catalog  # noqa: E402
from bcb_microdados_fetcher.lake import converter  # noqa: E402
from bcb_microdados_fetcher.storage import DataRepository  # noqa: E402

from .test_discovery import _api  # noqa: E402

SOURCE_ID = "bcb-microdados"
HOJE = dt.date(2026, 12, 9)
ESTBAN = ("estban-agencia", "estban-municipio")
RENOMEADOS = ("scr", *ESTBAN, "pix-municipio-transacoes", "scr-sub-regiao")
ANTIGOS = (
    "estban_agencia",
    "estban_municipio",
    "pix_municipio_transacoes",
    "scr_sub_regiao",
    "scr_data",
    "scr_risco",
    "estatistica_bancaria",
    "pix_municipio",
)


def test_ids_seguem_a_gramatica_estrita() -> None:
    for dataset in RENOMEADOS:
        colecao = "estban" if dataset in ESTBAN else None
        problemas = identifiers.check_dataset_id(
            dataset, source_id=SOURCE_ID, collection=colecao, strict=True
        )
        assert problemas == [], dataset
        assert dataset in converter.datasets()
        assert dataset in catalog.GROUPS
    assert not set(ANTIGOS) & set(converter.datasets())
    assert not set(ANTIGOS) & set(catalog.GROUPS)


def test_ligacao_um_para_um_entre_bruto_e_lake() -> None:
    pastas = set(catalog.GROUPS)
    problemas = identifiers.check_lake_linkage(
        pastas, converter.datasets(), strict=True
    )
    assert problemas == []


def test_grupo_pasta_e_prefixo_do_arquivo(tmp_path: Path) -> None:
    """Cada entrada vai para ``<grupo>/<grupo>_<período>``, e o id da entrada é o
    nome do arquivo sem o carimbo e a extensão."""
    rep = catalog.discover(_api())
    entradas = [e for g in RENOMEADOS for e in rep.entries[g]]
    assert {e.group for e in entradas} == set(RENOMEADOS)
    repo = DataRepository(tmp_path)
    vistos: set[Path] = set()
    for entrada in entradas:
        entry = entrada.to_dict()
        caminho = repo.path_for_entry(entry, last_modified=HOJE)
        pasta = caminho.relative_to(tmp_path).parts[0]
        assert pasta == entry["group"] == entry["base_id"], entry["id"]
        assert caminho.name.startswith(f"{pasta}_"), caminho.name
        assert file_key(caminho) == entry["id"], entry["id"]
        assert caminho not in vistos
        vistos.add(caminho)


@pytest.mark.parametrize(
    ("grupo", "primeiro", "carimbo"),
    [
        ("estban-agencia", "estban-agencia_1988-07", True),
        ("estban-municipio", "estban-municipio_1988-07", True),
        ("scr", "scr_2012", True),
        ("pix-municipio-transacoes", "pix-municipio-transacoes_2020-11", False),
        ("scr-sub-regiao", "scr-sub-regiao_2006-01", False),
    ],
)
def test_nome_do_arquivo_no_bruto(
    tmp_path: Path, grupo: str, primeiro: str, carimbo: bool
) -> None:
    rep = catalog.discover(_api())
    entry = rep.entries[grupo][0].to_dict()
    assert entry["id"] == primeiro
    caminho = DataRepository(tmp_path).path_for_entry(entry, last_modified=HOJE)
    ext = entry["ext"]
    esperado = f"{primeiro}@{HOJE:%Y%m%d}.{ext}" if carimbo else f"{primeiro}.{ext}"
    assert caminho == tmp_path / grupo / esperado


def test_apelidos_so_com_hifen_e_estban_reune_os_dois_grupos() -> None:
    for antigo in ANTIGOS:
        assert catalog.resolve_group(antigo) == [], antigo
        with pytest.raises(ValueError, match="Grupo desconhecido"):
            catalog.list_datasets(antigo)
    assert sorted(catalog.resolve_group("estban")) == list(ESTBAN)
    assert sorted(catalog.resolve_group("estatistica-bancaria")) == list(ESTBAN)
    assert catalog.resolve_group("scr-data") == ["scr"]
    assert catalog.resolve_group("pix") == ["pix-municipio-transacoes"]
    assert catalog.resolve_group("pix-municipio") == ["pix-municipio-transacoes"]
    assert catalog.resolve_group("scr-risco") == ["scr-sub-regiao"]
    # nenhum apelido tapa o nome de um grupo e todos seguem a gramática
    assert not set(catalog.GROUP_ALIASES) & set(catalog.GROUPS)
    for apelido in catalog.GROUP_ALIASES:
        assert identifiers.check_dataset_id(apelido, source_id=SOURCE_ID) == [], apelido


def test_o_lake_nao_le_a_pasta_legada_da_estban(tmp_path: Path) -> None:
    """A pasta ``estban`` e os nomes ``estban_*`` não são mais reconhecidos: o bruto
    antigo é renomeado antes (``quantilica.renomeacoes``)."""
    raw = tmp_path / "raw"
    for pasta, nome in (
        ("estban", "estban_agencia_2024-06@20261101.zip"),
        ("pix_municipio_transacoes", "pix_municipio_transacoes_2025-09.json"),
        ("scr_sub_regiao", "scr_sub_regiao_2026-09.json"),
    ):
        (raw / pasta).mkdir(parents=True)
        with zipfile.ZipFile(raw / pasta / nome, "w") as zf:
            zf.writestr("x.csv", b"a;b\n1;2\n")
    lake = tmp_path / "lake"
    res = converter.convert(raw, lake)
    assert (res.converted, res.skipped, res.errors) == (0, 0, [])
    assert not list(lake.rglob("*.parquet"))
    itens = converter.inventory(raw)
    assert {i.skip_reason for i in itens} == {"nao_tabular"}
    assert {i.dataset for i in itens} == {None}


def test_scr_so_converte_o_prefixo_novo(tmp_path: Path) -> None:
    """``scr/scrdata_*`` (bruto ainda não renomeado) não é lido: gravaria chaves
    antigas ao lado das novas na mesma partição e duplicaria as linhas."""
    from .test_lake import _scr_csv

    raw = tmp_path / "raw"
    pasta = raw / "scr"
    pasta.mkdir(parents=True)
    antigo = pasta / "scrdata_2024@20261101.zip"
    novo = pasta / "scr_2024@20261101.zip"
    for caminho in (antigo, novo):
        with zipfile.ZipFile(caminho, "w") as zf:
            zf.writestr("scrdata_202401.csv", _scr_csv(1))

    itens = {i.path: i for i in converter.inventory(raw)}
    assert (itens[antigo].dataset, itens[antigo].skip_reason) == (None, "nao_tabular")
    assert (itens[novo].dataset, itens[novo].skip_reason) == ("scr", None)

    lake = tmp_path / "lake"
    res = converter.convert(raw, lake)
    assert (res.converted, res.skipped, res.errors) == (1, 0, [])
    parquets = list((lake / SOURCE_ID / "scr").rglob("*.parquet"))
    assert len(parquets) == 1 and parquets[0].name.startswith("scr_2024__")

    # só o nome antigo: nada é convertido
    novo.unlink()
    lake2 = tmp_path / "lake2"
    res = converter.convert(raw, lake2)
    assert (res.converted, res.skipped, res.errors) == (0, 0, [])
    assert not list(lake2.rglob("*.parquet"))
