"""Regra de renomeação do bruto do BCB (convenção do identificador)."""

from __future__ import annotations

import os
import re
import tomllib
from pathlib import Path

import pytest

from bcb_microdados_fetcher.renomeacoes import SIDECAR, renomear

#: pasta ``bcb-microdados`` do bruto real (``.../raw/bcb-microdados``); sem ela o teste
#: dos nomes reais é pulado.
RAW = Path(os.environ.get("BCB_MICRODADOS_RAW_DIR", "dados-reais-indisponiveis"))
FILENAME = re.compile(
    r"^(?P<pasta>[a-z0-9]+(?:-[a-z0-9]+)*)_(?P<token>\d{4}(?:-\d{2})?)"
    r"(?:@\d{8}(?:T\d{6})?)?\.[a-z0-9]+$"
)
#: pastas do bruto que mudam (as outras já estão na convenção ou migram à parte).
LEGADAS = ("estban", "pix_municipio_transacoes", "scr_sub_regiao", "scr")


def test_estban_agencia_ganha_pasta_propria_e_mantem_o_carimbo() -> None:
    assert (
        renomear("bcb-microdados/estban/estban_agencia_1988-07@20230810.zip")
        == "bcb-microdados/estban-agencia/estban-agencia_1988-07@20230810.zip"
    )
    # CSV solto (formato antigo de alguns meses)
    assert (
        renomear("bcb-microdados/estban/estban_agencia_2023-01@20231004.csv")
        == "bcb-microdados/estban-agencia/estban-agencia_2023-01@20231004.csv"
    )


def test_estban_municipio_ganha_pasta_propria() -> None:
    assert (
        renomear("bcb-microdados/estban/estban_municipio_2026-06@20261203.zip")
        == "bcb-microdados/estban-municipio/estban-municipio_2026-06@20261203.zip"
    )


def test_carimbo_com_hora_e_mantido() -> None:
    assert (
        renomear("bcb-microdados/estban/estban_agencia_2024-03@20240402T101500.zip")
        == "bcb-microdados/estban-agencia/estban-agencia_2024-03@20240402T101500.zip"
    )


def test_pix_e_scr_sub_regiao_nao_ganham_carimbo() -> None:
    novo = renomear(
        "bcb-microdados/pix_municipio_transacoes/pix_municipio_transacoes_2020-11.json"
    )
    assert novo == (
        "bcb-microdados/pix-municipio-transacoes/pix-municipio-transacoes_2020-11.json"
    )
    novo = renomear("bcb-microdados/scr_sub_regiao/scr_sub_regiao_2006-01.json")
    assert novo == "bcb-microdados/scr-sub-regiao/scr-sub-regiao_2006-01.json"
    assert "@" not in novo


def test_scr_mantem_a_pasta_e_troca_o_prefixo() -> None:
    assert (
        renomear("bcb-microdados/scr/scrdata_2012@20260416.zip")
        == "bcb-microdados/scr/scr_2012@20260416.zip"
    )


def test_sidecar_segue_o_arquivo() -> None:
    assert (
        renomear("bcb-microdados/estban/estban_agencia_1988-07@20230810.zip" + SIDECAR)
        == "bcb-microdados/estban-agencia/estban-agencia_1988-07@20230810.zip" + SIDECAR
    )
    assert (
        renomear("bcb-microdados/scr/scrdata_2026@20261105.zip" + SIDECAR)
        == "bcb-microdados/scr/scr_2026@20261105.zip" + SIDECAR
    )
    # o sidecar do que já está na convenção não muda
    assert renomear("bcb-microdados/scr/scr_2026@20261105.zip" + SIDECAR) is None


@pytest.mark.parametrize(
    "caminho",
    [
        "bcb-microdados/estban-agencia/estban-agencia_1988-07@20230810.zip",
        "bcb-microdados/estban-municipio/estban-municipio_2026-06@20261203.zip",
        "bcb-microdados/pix-municipio-transacoes/pix-municipio-transacoes_2020-11.json",
        "bcb-microdados/scr-sub-regiao/scr-sub-regiao_2006-01.json",
        "bcb-microdados/scr/scr_2012@20260416.zip",
        # o que não muda: sem regra para estas pastas, nem validação
        "bcb-microdados/cosif/cosif_bancos_1988-07@20230509.zip",
        "bcb-microdados/expectativas-selic/expectativas-selic_2004@20261209.json",
        "bcb-microdados/juros-consulta-datas/juros-consulta-datas@20261209.json",
        "bcb-microdados/_documentacao/estban/dicionario.md",
        # outra fonte, ou caminho sem pasta de dataset
        "b3/estban/estban_agencia_1988-07@20230810.zip",
        "bcb-microdados/estban",
        "bcb-microdados/scr",
    ],
)
def test_idempotente_e_ignora_o_que_nao_muda(caminho: str) -> None:
    assert renomear(caminho) is None


@pytest.mark.parametrize(
    "caminho",
    [
        # prefixo ou tipo desconhecido
        "bcb-microdados/estban/estban_X_1988-07@20230810.zip",
        "bcb-microdados/estban/estban_1988-07@20230810.zip",
        "bcb-microdados/estban/outro_agencia_1988-07@20230810.zip",
        # o nome novo na pasta antiga não é adivinhado
        "bcb-microdados/estban/estban-agencia_1988-07@20230810.zip",
        # período impossível ou sem hífen
        "bcb-microdados/estban/estban_agencia_1988-13@20230810.zip",
        "bcb-microdados/estban/estban_agencia_198807@20230810.zip",
        "bcb-microdados/pix_municipio_transacoes/pix_municipio_transacoes_2020-00.json",
        "bcb-microdados/scr_sub_regiao/scr_sub_regiao_200601.json",
        # extensão fora da conhecida
        "bcb-microdados/estban/estban_agencia_1988-07@20230810.xlsx",
        "bcb-microdados/pix_municipio_transacoes/pix_municipio_transacoes_2020-11.csv",
        "bcb-microdados/scr/scrdata_2012@20260416.json",
        # carimbo malformado
        "bcb-microdados/estban/estban_agencia_1988-07@2023.zip",
        # scr: só anual
        "bcb-microdados/scr/scrdata_2024-03@20261101.csv",
        "bcb-microdados/scr/scr_2024-03@20261101.csv",
        "bcb-microdados/scr/LEIAME.md",
        # profundidade e arquivo solto
        "bcb-microdados/estban/2023/estban_agencia_2023-01@20230810.zip",
        "bcb-microdados/estban/LEIAME.md",
        "bcb-microdados/scr/subpasta/scrdata_2012@20260416.zip",
        "bcb-microdados/pix_municipio_transacoes/x/pix_municipio_transacoes_2020-11.json",
        # sidecar de nome fora do padrão
        "bcb-microdados/estban/outro.zip" + SIDECAR,
    ],
)
def test_nome_fora_do_padrao_sob_pasta_legada_e_erro(caminho: str) -> None:
    with pytest.raises(ValueError, match="fora do padrão"):
        renomear(caminho)


def test_resolve_pelo_protocolo_do_core() -> None:
    renames = pytest.importorskip("quantilica.core.renames")
    got = renames.resolve(
        renomear, "bcb-microdados/estban/estban_municipio_2023-01@20230810.csv"
    )
    assert got == renames.Renomeacao(
        "bcb-microdados/estban-municipio/estban-municipio_2023-01@20230810.csv",
        "estban-municipio",
    )
    got = renames.resolve(renomear, "bcb-microdados/scr/scrdata_2012@20260416.zip")
    assert got == renames.Renomeacao("bcb-microdados/scr/scr_2012@20260416.zip", "scr")
    assert renames.resolve(renomear, "bcb-microdados/scr/scr_2012@20260416.zip") is None


def test_ponto_de_entrada_declarado_no_pyproject() -> None:
    raiz = Path(__file__).resolve().parents[1]
    dados = tomllib.loads((raiz / "pyproject.toml").read_text(encoding="utf-8"))
    pontos = dados["project"]["entry-points"]["quantilica.renomeacoes"]
    assert pontos == {"bcb-microdados": "bcb_microdados_fetcher.renomeacoes:renomear"}


def test_regra_instalada_e_a_deste_pacote() -> None:
    renames = pytest.importorskip("quantilica.core.renames")
    regra = renames.load_rule("bcb-microdados")
    if regra is None:
        pytest.skip("pacote instalado sem o ponto de entrada (ambiente antigo)")
    assert regra is renomear


def _nomes_reais() -> dict[str, list[str]]:
    """Os arquivos do bruto por pasta de 1º nível (dados e sidecars), caminho relativo
    à raiz do bruto (``bcb-microdados/<pasta>/<arquivo>``)."""
    por_pasta: dict[str, list[str]] = {}
    for p in sorted(RAW.rglob("*")):
        if p.is_file():
            rel = p.relative_to(RAW.parent).as_posix()
            por_pasta.setdefault(rel.split("/")[1], []).append(rel)
    return por_pasta


@pytest.mark.skipif(
    not RAW.is_dir(),
    reason="defina BCB_MICRODADOS_RAW_DIR com a pasta bcb-microdados do bruto real",
)
def test_nomes_reais_do_bruto(capsys: pytest.CaptureFixture[str]) -> None:
    """Todos os arquivos das pastas legadas: nenhum fora do padrão, nenhum destino
    repetido, todo nome novo na gramática, com o prefixo igual à pasta."""
    identifiers = pytest.importorskip("quantilica.core.identifiers")
    renames = pytest.importorskip("quantilica.core.renames")
    from quantilica.core.lake import file_key

    por_pasta = _nomes_reais()
    assert por_pasta, "nenhuma pasta no bruto"
    todos = {n for nomes in por_pasta.values() for n in nomes}
    pares: dict[str, str] = {}
    contagens: dict[str, tuple[int, int, int]] = {}
    for pasta, nomes in por_pasta.items():
        dados = mudam = sidecars = 0
        for antigo in nomes:
            novo = renomear(antigo)  # ValueError = nome real fora do padrão
            eh_sidecar = antigo.endswith(SIDECAR)
            sidecars += eh_sidecar
            dados += not eh_sidecar
            if novo is None:
                continue
            pares[antigo] = novo
            mudam += not eh_sidecar
        contagens[pasta] = (dados, sidecars, mudam)
    with capsys.disabled():
        print()
        for pasta, (dados, sidecars, mudam) in contagens.items():
            if pasta in LEGADAS or mudam:
                print(
                    f"  bcb-microdados/{pasta}: {dados} arquivo(s) de dados, "
                    f"{sidecars} manifesto(s), {mudam} renomeado(s)"
                )
    if not pares:
        # o acervo já foi renomeado: a regra é idempotente (nenhum nome muda)
        assert all(renomear(n) is None for nomes in por_pasta.values() for n in nomes)
        return
    # nenhum par colidindo e nenhum novo igual a um nome já existente
    assert len(set(pares.values())) == len(pares)
    assert not set(pares.values()) & todos
    # só as pastas legadas mudam; nas outras a regra devolve None
    assert {a.split("/")[1] for a in pares} <= set(LEGADAS)
    for antigo, novo in pares.items():
        if antigo.endswith(SIDECAR):
            # o sidecar acompanha o arquivo de dados (inclusive o que ficou sem ele,
            # como o do download descartado por geração anterior)
            assert novo == f"{renomear(antigo.removesuffix(SIDECAR))}{SIDECAR}"
            continue
        partes = novo.split("/")
        assert len(partes) == 3 and partes[0] == "bcb-microdados"
        pasta, nome = partes[1], partes[2]
        assert identifiers.check_dataset_id(pasta, source_id="bcb-microdados") == []
        achado = FILENAME.match(nome)
        assert achado is not None, novo
        assert achado["pasta"] == pasta  # prefixo = pasta
        assert file_key(nome) == identifiers.entry_id(pasta, achado["token"])
        assert ("@" in antigo) == ("@" in novo)  # não inventa carimbo
        assert renomear(novo) is None  # idempotente
        got = renames.resolve(renomear, antigo)
        assert got is not None and got.dataset_id == pasta
