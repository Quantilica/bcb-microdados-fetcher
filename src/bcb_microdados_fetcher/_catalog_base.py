"""Shared types and helper constructors for bcb-microdados-fetcher catalogs."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import Any

from quantilica.core import catalog
from quantilica.core.catalog import GroupInfo as GroupInfo


@dataclass(frozen=True)
class DatasetEntry(catalog.DatasetEntry):
    """Represents a single dataset entry to be downloaded."""

    source: str = "bcb-microdados"
    extra: dict[str, Any] | None = None


annual_datasets = partial(catalog.annual_datasets, entry_cls=DatasetEntry)
