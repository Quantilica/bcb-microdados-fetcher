"""A fachada ``bcb_microdados_fetcher.lake`` e os seus
módulos, para os testes."""

from __future__ import annotations

import importlib
from typing import Any

import pytest

NOMES = (
    "lake",
    "lake_comum",
    "lake_cosif_grupos",
    "lake_cosif_leitura",
    "lake_inventario",
    "lake_membros",
    "lake_mensal",
    "lake_olinda",
)


def remendar(monkeypatch: pytest.MonkeyPatch, nome: str, valor: Any) -> None:
    """Troca ``nome`` em todo módulo do lake que o tem.

    Cada módulo enxerga os próprios globais: trocar só na fachada não muda o que o
    código dos outros chama.
    """
    modulos = [importlib.import_module(f"bcb_microdados_fetcher.{m}") for m in NOMES]
    donos = [m for m in modulos if nome in vars(m)]
    assert donos, nome
    for modulo in donos:
        monkeypatch.setattr(modulo, nome, valor)
