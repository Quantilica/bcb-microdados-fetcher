"""Um nome só nos 33 conjuntos do Olinda (Focus, juros, agências, pagamentos, SICOR).

Grupo do catálogo, pasta do bruto, dataset do lake, página da documentação e prefixo
do arquivo são o mesmo id em kebab. A ESTBAN, o SCR e o Pix têm as verificações em
``test_ids_kebab.py``; o ``cosif`` (prefixo ``cosif_<segmento>``) fica à parte.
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
    MODO_ANO_MES,
    MODO_FUNCAO,
    MODO_RETRATO,
    OLINDA_ODATA_DATASETS,
    OlindaDataset,
)
from bcb_microdados_fetcher.lake import (  # noqa: E402
    ODATA_DATASETS,
    contrato,
    converter,
)
from bcb_microdados_fetcher.odata_sync import (  # noqa: E402
    retrato_filename,
    serialize_rows,
)
from bcb_microdados_fetcher.storage import DataRepository  # noqa: E402

SOURCE_ID = "bcb-microdados"
HOJE = dt.date(2026, 12, 9)


def _entradas() -> list[dict]:
    return [e for d in OLINDA_ODATA_DATASETS for e in catalog.list_datasets(d)]


def test_ids_seguem_a_gramatica_estrita() -> None:
    assert len(ODATA_DATASETS) == 33 == len(set(ODATA_DATASETS))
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


_EXEMPLO_DE_DATA = {
    "ymd": "2026-01-02",
    "dmy": "02/01/2026",
    "mmaaaa": "01/2026",
    "aaaamm": "2026-01",
    "mmm-aaaa": "Jan-2026",
}


def _linha_valida(dataset: str) -> dict:
    """Uma linha da fonte que o contrato do dataset aceita, uma coluna por campo."""
    linha: dict = {}
    for campo in contrato(dataset).fields:
        fonte = campo.nome_na_fonte[0]
        if campo.tipo == "date":
            linha[fonte] = _EXEMPLO_DE_DATA[campo.formato]
        elif campo.tipo == "bool":
            linha[fonte] = campo.verdadeiro[0]
        elif campo.tipo in ("int32", "int64"):
            linha[fonte] = 1
        elif campo.tipo == "float64":
            linha[fonte] = 1.5
        else:
            linha[fonte] = "1"
    return linha


def _chave_de_2026(spec: OlindaDataset) -> str | int:
    """O valor da coluna do período, de 2026, no formato de cada conjunto."""
    if spec.modo == MODO_ANO_MES:
        return "2026"
    if spec.modo == MODO_FUNCAO:
        return {
            "AnoMes": "202601",
            "datatrimestre": "2026-03-31",
            "trimestre": 20261,
        }[spec.key or ""]
    return "2026-01" if spec.monthly_key else "2026-01-02"


def test_conversor_grava_exatamente_o_que_declara(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    for spec in OLINDA_ODATA_DATASETS.values():
        linha = _linha_valida(spec.dataset)
        if spec.key is not None:
            linha[spec.key] = _chave_de_2026(spec)
        nome = spec.dataset + ("" if spec.key is None else "_2026")
        pasta = raw / spec.dataset
        pasta.mkdir(parents=True)
        arquivo = f"{nome}@20261209.json"
        if spec.modo == MODO_RETRATO:  # data da posição (02/01/2026) no nome
            arquivo = retrato_filename(spec, dt.date(2026, 1, 2), dt.date(2026, 12, 9))
        (pasta / arquivo).write_bytes(serialize_rows(spec, [linha]))
    lake = tmp_path / "lake"
    res = converter.convert(raw, lake, datasets=list(ODATA_DATASETS))
    assert res.errors == [] and res.converted == 33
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
        "expectativas-focus",
    ):
        assert catalog.GROUP_ALIASES[apelido] == focus
    for apelido in ("juros", "taxas-juros", "taxa-juros"):
        assert catalog.GROUP_ALIASES[apelido] == juros
    # nenhum apelido tapa o nome de um grupo
    assert not set(catalog.GROUP_ALIASES) & set(catalog.GROUPS)
