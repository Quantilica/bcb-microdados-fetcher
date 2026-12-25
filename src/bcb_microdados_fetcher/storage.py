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
            # Funções OData mensais (Pix, SCR por sub-região): o Olinda não devolve
            # Last-Modified e sem carimbo @data o nome mudaria todo dia e o arquivo
            # seria baixado de novo. Reforçar com --force.
            return self.storage.path_for(f"{group}/{base_id}_{year}-{month:02d}.{ext}")
        # Conjuntos OData do Olinda (Focus, juros): ``<pasta>_<AAAA>@<carimbo>.json``,
        # um por ano da chave de data, ou ``<pasta>@<carimbo>.json`` na dimensão. O
        # carimbo é o dia da coleta que mudou o arquivo (``odata_sync.latest_version``).
        # O retrato (``agencias``) cai neste ramo só como caminho provisório: o arquivo
        # leva a data da posição lida da resposta (``agencias_AAAA-MM-DD@<carimbo>``,
        # ``odata_sync.retrato_filename``) e só se conhece depois da consulta.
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
            partition = f"{year}-T{int(quarter)}"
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
