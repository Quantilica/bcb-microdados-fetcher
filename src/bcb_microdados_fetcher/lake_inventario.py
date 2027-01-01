"""De qual dataset é um bruto e se um COSIF mensal vem sem dados.

Parte de :mod:`bcb_microdados_fetcher.lake`, que reexporta estes nomes.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from quantilica.analytics.lake_comum import membros_csv

from bcb_microdados_fetcher.constants import (
    COSIF_SEGMENTOS,
    ESTBAN_DATASETS,
    MODO_RETRATO,
    OLINDA_ODATA_DATASETS,
    SCR_DATASET,
)
from bcb_microdados_fetcher.lake_comum import (
    _COSIF_HEADER_PREFIXES,
    OLINDA_DATASETS,
    _menciona_csv,
)
from bcb_microdados_fetcher.lake_olinda import _odata_do_arquivo
from bcb_microdados_fetcher.odata_sync import data_do_retrato

#: acima deste tamanho (descomprimido) um membro nunca e tratado como vazio
_EMPTY_MEMBER_MAX = 64 * 1024
#: linha-aviso que o BCB grava no lugar dos dados de um segmento sem movimento
_NO_DATA_MARK = "NAO EXISTE DADOS"


def _is_data_line(line: str) -> bool:
    """Linha nao vazia e que nao e o aviso de "sem dados"."""
    stripped = line.strip()
    return bool(stripped) and _NO_DATA_MARK not in stripped.upper()


def _csv_text_has_rows(text: str, prefixes: tuple[str, ...]) -> bool:
    """Ha linha de dados depois do cabecalho? (mesma regra do ``_preamble_skip``).

    A linha-aviso "NAO EXISTE DADOS PARA ESTE SEGMENTO" (consorcios de 2009 e
    2010) nao conta como dado.
    """
    lines = text.splitlines()
    header = next(
        (
            i
            for i, line in enumerate(lines[:15])
            if any(line.strip().startswith(p) for p in prefixes)
        ),
        0,
    )
    return any(_is_data_line(line) for line in lines[header + 1 :])


def _cosif_is_header_only(raw_file: Path) -> bool:
    """O BCB publica meses sem dados (ex.: consorcios 1988-07 a 1991-08) como CSV
    so com preambulo e cabecalho, ou com a linha-aviso no lugar dos dados.
    ``True`` se todo membro e assim; qualquer problema de leitura devolve
    ``False`` (o conversor reporta o erro)."""
    try:
        names = membros_csv(raw_file, _menciona_csv)
        if names is None:
            if raw_file.stat().st_size > _EMPTY_MEMBER_MAX:
                return False
            blobs = [raw_file.read_bytes()]
        elif not names:
            return False
        else:
            blobs = []
            with zipfile.ZipFile(raw_file) as zf:
                for name in names:
                    if zf.getinfo(name).file_size > _EMPTY_MEMBER_MAX:
                        return False
                    blobs.append(zf.read(name))
    except (OSError, zipfile.BadZipFile, KeyError):
        return False
    return not any(
        _csv_text_has_rows(b.decode("latin-1"), _COSIF_HEADER_PREFIXES) for b in blobs
    )


def _e_scr(raw_file: Path) -> bool:
    """Arquivo do SCR.data: pasta ``scr/`` e nome ``scr_<período>``.

    O nome antigo (``scrdata_*``) não é lido: gravaria chaves de lake ao lado das
    novas na mesma partição e duplicaria as linhas. O bruto antigo é renomeado antes
    (``quantilica.renomeacoes``).
    """
    return (
        raw_file.parent.name.lower() == SCR_DATASET
        and raw_file.name.lower().startswith(f"{SCR_DATASET}_")
    )


def _dataset_do_bruto(raw_file: Path) -> str | None:
    """O dataset que o ``convert`` daria a ``raw_file`` (``None`` se a nenhum)."""
    fname = raw_file.name.lower()
    parent = raw_file.parent.name.lower()
    if parent in OLINDA_ODATA_DATASETS:
        spec = OLINDA_ODATA_DATASETS[parent]
        if spec.modo == MODO_RETRATO:
            return spec.dataset if data_do_retrato(spec, raw_file) else None
        achado = _odata_do_arquivo(raw_file)
        return achado[0].dataset if achado else None
    if parent in OLINDA_DATASETS or parent in ESTBAN_DATASETS:
        return parent
    if _e_scr(raw_file):
        return SCR_DATASET
    if (
        "cosif" in fname
        or "cosif" in parent
        or any(m["sufixo"].lower() in fname for m in COSIF_SEGMENTOS.values())
    ):
        return "cosif"
    return None
