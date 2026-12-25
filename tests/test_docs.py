"""Documentação dos dados conforme a norma (normas/documentacao-dados no site)."""

from pathlib import Path

from quantilica.core import docs

from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS
from bcb_microdados_fetcher.lake import converter

DOCS = Path(__file__).parents[1] / "docs"
PREFIXOS = ("expectativas-", "juros-")


def test_documentacao_dos_dados() -> None:
    """Modo estrito: as regras de identificador valem como erro, sem avisos."""
    docs.assert_fetcher_docs(
        DOCS, converter.datasets(), converter.source_id, strict=True
    )


def test_documentacao_sem_avisos_nem_erros() -> None:
    assert (
        docs.check_fetcher_docs(DOCS, converter.datasets(), converter.source_id) == []
    )


def test_paginas_do_focus_e_dos_juros_sao_os_17_conjuntos() -> None:
    paginas = {
        p.stem for p in (DOCS / "datasets").glob("*.md") if p.stem.startswith(PREFIXOS)
    }
    assert paginas == {
        d.dataset
        for d in OLINDA_ODATA_DATASETS.values()
        if d.dataset.startswith(PREFIXOS)
    }


def test_estban_e_uma_colecao_de_dois_datasets() -> None:
    """Município e agência são datasets de pastas próprias, da coleção ``estban``."""
    for dataset in ("estban-municipio", "estban-agencia"):
        pagina = (DOCS / "datasets" / f"{dataset}.md").read_text(encoding="utf-8")
        assert f"\n  id: {dataset}\n  colecao: estban\n" in pagina
