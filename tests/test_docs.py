"""Documentação dos dados conforme a norma (normas/documentacao-dados no site)."""

from pathlib import Path

from quantilica.core import docs

from bcb_microdados_fetcher.constants import OLINDA_ODATA_DATASETS
from bcb_microdados_fetcher.lake import converter

PREFIXOS = ("expectativas-", "juros-")


def test_documentacao_dos_dados() -> None:
    docs.assert_fetcher_docs(
        Path(__file__).parents[1] / "docs", converter.datasets(), converter.source_id
    )


def test_documentacao_dos_17_conjuntos_do_focus_e_dos_juros_sem_avisos() -> None:
    """As 17 páginas seguem a norma de identificadores (os legados, ainda não).

    O modo estrito do conjunto todo reprovaria os seis ids legados com sublinhado;
    aqui o rigor vale só para os novos, página e ``.schema.json`` incluídos.
    """
    problemas = docs.check_fetcher_docs(
        Path(__file__).parents[1] / "docs", converter.datasets(), converter.source_id
    )
    novos = [
        p
        for p in problemas
        if any(Path(str(p.path)).name.startswith(prefixo) for prefixo in PREFIXOS)
    ]
    assert novos == []
    paginas = {
        p.stem
        for p in (Path(__file__).parents[1] / "docs" / "datasets").glob("*.md")
        if p.stem.startswith(PREFIXOS)
    }
    assert paginas == set(OLINDA_ODATA_DATASETS)
