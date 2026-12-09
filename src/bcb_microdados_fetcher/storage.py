"""File location management for bcb-microdados-fetcher."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from quantilica.core.storage import (
    BaseDataRepository,
    build_stamped_filename,
    stamp_filename,
)


class DataRepository(BaseDataRepository):
    """Manages local storage for bcb-microdados-fetcher raw files."""

    def __init__(self, root: Path | str) -> None:
        super().__init__(root)

    def path_for_entry(
        self,
        entry: dict[str, Any],
        *,
        last_modified: dt.date | None = None,
    ) -> Path:
        """Compute the local path for a dataset entry."""
        group = entry.get("group", "default")
        ext = entry.get("ext", "csv")
        base_id = entry.get("base_id", entry.get("id", "dataset"))
        year = entry.get("year")
        month = entry.get("month")
        quarter = entry.get("quarter")
        slug = entry.get("slug")

        timestamp = last_modified or dt.date.today()

        extra = entry.get("extra") or {}
        if extra.get("stable_name") and year is not None and month is not None:
            # Olinda não devolve Last-Modified: sem carimbo @data o nome mudaria
            # todo dia e o arquivo seria baixado de novo. Reforçar com --force.
            return self.storage.path_for(f"{group}/{base_id}_{year}-{month:02d}.{ext}")
        if extra.get("stable_name") and month is None:
            # Conjuntos OData do Olinda (Focus, juros): um arquivo por ano da chave
            # de data, ou um só na dimensão, reescrito no lugar pelo sync incremental.
            stem = base_id if year is None else f"{base_id}_{year}"
            return self.storage.path_for(f"{group}/{stem}.{ext}")

        if year is None:
            filename = stamp_filename(base_id, ext, timestamp)
        elif month is not None:
            partition = f"{year}-{month:02d}"
            if slug:
                partition = f"{partition}_{slug}"
            filename = build_stamped_filename(
                base_id, partition, ext=ext, timestamp=timestamp
            )
        elif quarter is not None:
            partition = f"{year}-T{quarter:02d}"
            if slug:
                partition = f"{partition}_{slug}"
            filename = build_stamped_filename(
                base_id, partition, ext=ext, timestamp=timestamp
            )
        else:
            partition = str(year)
            if slug:
                partition = f"{partition}_{slug}"
            filename = build_stamped_filename(
                base_id, partition, ext=ext, timestamp=timestamp
            )

        return self.storage.path_for(f"{group}/{filename}")
