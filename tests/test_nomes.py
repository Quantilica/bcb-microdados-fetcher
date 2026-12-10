"""Um nome só nos 17 conjuntos do Focus e das taxas de juros.

Grupo do catálogo, pasta do bruto, dataset do lake, página da documentação e prefixo
do arquivo são o mesmo id em kebab. Os ids legados da fonte (``scr``, ``estban_*``,
``cosif``, ``pix_*``) migram à parte e ficam fora destas verificações.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

identifiers = pytest.importorskip("quantilica.core.identifiers")

from quantilica.core.lake import file_key  # noqa: E402

from bcb_microdados_fetcher import catalog  # noqa: E402
from bcb_microdados_fetcher.constants import (  # noqa: E402
    EXPECTATIVAS_DATASETS,
    JUROS_DATASETS,
    OLINDA_ODATA_DATASETS,
)
from bcb_microdados_fetcher.lake import ODATA_DATASETS, converter  # noqa: E402
from bcb_microdados_fetcher.odata_sync import serialize_rows  # noqa: E402
from bcb_microdados_fetcher.storage import DataRepository  # noqa: E402

SOURCE_ID = "bcb-microdados"
HOJE = dt.date(2026, 12, 9)


def _entradas() -> list[dict]:
    return [e for d in OLINDA_ODATA_DATASETS for e in catalog.list_datasets(d)]


def test_ids_seguem_a_gramatica_estrita() -> None:
    assert len(ODATA_DATASETS) == 17 == len(set(ODATA_DATASETS))
    for dataset in ODATA_DATASETS:
        problemas = identifiers.check_dataset_id(
            dataset, source_id=SOURCE_ID, strict=True
        )
        assert problemas == [], dataset
    # o nome do grupo é o do dataset, que é o do lake
    assert set(ODATA_DATASETS) == set(OLINDA_ODATA_DATASETS) <= set(catalog.GROUPS)
    assert set(ODATA_DATASETS) <= set(converter.datasets())


def test_grupo_pasta_e_prefixo_do_arquivo(tmp_path: Path) -> None:
    repo = DataRepository(tmp_path)
    pastas: set[str] = set()
    caminhos: set[Path] = set()
    for entry in _entradas():
        caminho = repo.path_for_entry(entry, last_modified=HOJE)
        pasta = caminho.relative_to(tmp_path).parts[0]
        assert pasta == entry["group"] == entry["base_id"], entry["id"]
        assert caminho.name.startswith((f"{pasta}_", f"{pasta}@")), caminho.name
        assert file_key(caminho) == entry["id"], entry["id"]
        assert caminho.name.endswith(f"@{HOJE:%Y%m%d}.json")
        assert caminho not in caminhos
        caminhos.add(caminho)
        pastas.add(pasta)
    assert pastas == set(ODATA_DATASETS)


def test_ligacao_um_para_um_entre_bruto_e_lake() -> None:
    pastas = {e["group"] for e in _entradas()}
    problemas = identifiers.check_lake_linkage(pastas, ODATA_DATASETS, strict=True)
    assert problemas == []


def test_conversor_grava_exatamente_o_que_declara(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    for spec in OLINDA_ODATA_DATASETS.values():
        linha = {"Coluna": "x"}
        if spec.key is not None:
            linha[spec.key] = "2026-01" if spec.monthly_key else "2026-01-02"
        nome = spec.dataset + ("" if spec.key is None else "_2026")
        pasta = raw / spec.dataset
        pasta.mkdir(parents=True)
        (pasta / f"{nome}@20261209.json").write_bytes(serialize_rows(spec, [linha]))
    lake = tmp_path / "lake"
    res = converter.convert(raw, lake, datasets=list(ODATA_DATASETS))
    assert res.errors == [] and res.converted == 17
    gravados = {p.name for p in (lake / SOURCE_ID).iterdir()}
    problemas = identifiers.check_declared_outputs(
        ODATA_DATASETS, gravados, strict=True
    )
    assert problemas == []
    # o alias do ``_dataset.json`` é o id com ``-`` trocado por ``_``
    for dataset in ODATA_DATASETS:
        meta = json.loads((lake / SOURCE_ID / dataset / "_dataset.json").read_text())
        assert meta["dataset_id"] == dataset
        assert meta["alias"] == identifiers.derive_alias(dataset)


def test_apelidos_de_grupo_reunem_os_conjuntos_de_cada_servico() -> None:
    focus = [d.dataset for d in EXPECTATIVAS_DATASETS]
    juros = [d.dataset for d in JUROS_DATASETS]
    assert len(focus) == 13 and len(juros) == 4
    for apelido in (
        "expectativas",
        "focus",
        "expectativas_focus",
        "expectativas-focus",
    ):
        assert catalog.GROUP_ALIASES[apelido] == focus
    for apelido in ("juros", "taxas_juros", "taxa_juros", "taxas-juros", "taxa-juros"):
        assert catalog.GROUP_ALIASES[apelido] == juros
    # nenhum apelido tapa o nome de um grupo
    assert not set(catalog.GROUP_ALIASES) & set(catalog.GROUPS)
