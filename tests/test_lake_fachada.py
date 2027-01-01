"""``bcb_microdados_fetcher.lake`` continua sendo a porta de entrada do conversor."""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

pytest.importorskip("polars")

from bcb_microdados_fetcher import lake  # noqa: E402

from .lake_modulos import NOMES  # noqa: E402

_PASTA = Path(lake.__file__).parent

#: o que o módulo único definia; quem importa de
#: ``bcb_microdados_fetcher.lake`` conta com eles
_DEFINIDOS = """
    BcbMicrodadosLakeConverter CONTRACTS_PACKAGE COSIF_CONVERTER_VERSION
    COSIF_PARTITION_KEYS CosifInfo DATASETS ENCODINGS ERROR_LIMIT ODATA_DATASETS
    OLINDA_DATASETS RETRATO_PARTITION_KEYS _CHUNK _CONVERTER _COSIF_HEADER_PREFIXES
    _CosifMember _EMPTY_MEMBER_MAX _NO_DATA_MARK _OLINDA_VAZIO_MAX _PEEK_LIMITS
    _PERIODO _achar _alias _ano_da_chave _avisar _aviso _convert_cosif_groups
    _convert_members _cosif_build _cosif_do_lake _cosif_is_header_only _cosif_peek
    _csv_text_has_rows _dataset_do_bruto _drop_stale_groups _drop_superseded _e_scr
    _em_dia _em_sigilo _estban_build _extract_year_month _first_value _group_member
    _head_as_utf8 _identify_cosif_segmento _is_data_line _iter_members
    _legacy_cosif_cleanup _menciona_csv _nunca_lida _odata_do_arquivo _olinda_vazio
    _parse_verbete _periodo_do_nome _preamble_skip _read_odata _read_olinda
    _read_retrato _registrada _report_legacy_cosif _scan _scr_build contrato
    converter logger
""".split()


def test_fachada_tem_todos_os_nomes_do_modulo_unico() -> None:
    assert [n for n in _DEFINIDOS if not hasattr(lake, n)] == []


def test_fachada_reexporta_o_mesmo_objeto_que_os_modulos_usam() -> None:
    for nome in NOMES[1:]:
        modulo = importlib.import_module(f"bcb_microdados_fetcher.{nome}")
        for definido, objeto in vars(modulo).items():
            if definido in _DEFINIDOS:
                assert getattr(lake, definido) is objeto, (nome, definido)


def test_modulos_do_lake_estao_todos_na_lista_e_abaixo_de_mil_linhas() -> None:
    arquivos = sorted(_PASTA.glob("lake*.py"))
    assert sorted(a.stem for a in arquivos) == sorted(NOMES)
    for arquivo in arquivos:
        assert len(arquivo.read_text(encoding="utf-8").splitlines()) < 1000, arquivo


def test_um_so_logger_e_o_nome_publico_da_classe() -> None:
    assert lake.logger.name == "bcb_microdados_fetcher.lake"
    assert lake.BcbMicrodadosLakeConverter.__module__ == "bcb_microdados_fetcher.lake"
    assert type(lake.converter) is lake.BcbMicrodadosLakeConverter


def test_modulos_nao_importam_a_fachada() -> None:
    for nome in NOMES[1:]:
        arvore = ast.parse((_PASTA / f"{nome}.py").read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.ImportFrom):
                assert no.module != "bcb_microdados_fetcher.lake", nome
