"""Conversor do bruto do BCB para o lake Hive em Parquet tipado.

O Parquet é tipado (``quantilica.schema_version`` 2). Cada dataset tem um contrato de
colunas, empacotado em ``contratos/<dataset_id>.columns.toml`` e lido por
:func:`contrato`: ele dá o nome de cada coluna do lake, casa-o com o cabeçalho da fonte
(``nome_na_fonte``) e diz como cada valor é lido (datas ``AAAA-MM-DD`` ou ``AAAAMM``,
vírgula decimal, sentinelas, flags ``S``/``N``). O conversor lê o bruto como texto,
faz só o que não cabe num contrato (desdobrar o ESTBAN em formato longo, derivar
``em_sigilo``, ``simbolo_moeda`` e ``plano_contas``, juntar membros do COSIF) e o motor
tipa. Coluna que o contrato não declara é erro; valor que não converte, também, acima
da tolerância do contrato.
"""

from __future__ import annotations

import codecs
import datetime as dt
import glob
import json
import logging
import os
import re
import tempfile
import unicodedata
import zipfile
from collections import Counter
from collections.abc import Iterator, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any, cast

try:
    import polars as pl
    import pyarrow.parquet as pq
    from quantilica.analytics.lake import (
        META_MEMBERS,
        ConvertResult,
        GroupMember,
        LakeWriter,
        footer_from_metadata,
        origin_matches,
        sha256_file,
    )
    from quantilica.analytics.lake_nomes import chave_de_casamento
    from quantilica.analytics.lake_tipos import TiposError, conform_polars
    from quantilica.analytics.schema import DataContract, parse_type
    from quantilica.core.lake import (
        LAYOUT_VERSION,
        SCHEMA_VERSION,
        DatasetDescriptor,
        Planned,
        composite_file_key,
        file_key,
        partition_dir,
        partition_types_for,
        select_current,
    )
except ImportError as exc:
    raise ImportError(
        "bcb_microdados_fetcher.lake requer o extra 'analysis': "
        "uv add 'bcb-microdados-fetcher[analysis]' "
        "--index https://index.quantilica.com/simple/"
    ) from exc

from . import __version__
from .constants import (
    COSIF_SEGMENTOS,
    ESTBAN_DATASETS,
    MODO_RETRATO,
    OLINDA_ODATA_DATASETS,
    PIX_DATASET,
    SCR_DATASET,
    SCR_SUBREGIAO_DATASET,
    SOURCE_ID,
    OlindaDataset,
    moeda_for_date,
)
from .odata_sync import data_do_retrato, read_rows

#: datasets dos conjuntos OData do Olinda (Focus, juros, agências, meios de pagamento e
#: SICOR), um por conjunto. A
#: pasta do bruto de cada um tem o mesmo nome (o grupo do ``sync``).
ODATA_DATASETS = tuple(OLINDA_ODATA_DATASETS)
DATASETS = [
    SCR_DATASET,
    *ESTBAN_DATASETS,
    "cosif",
    PIX_DATASET,
    SCR_SUBREGIAO_DATASET,
    *ODATA_DATASETS,
]
#: datasets Olinda (JSON mensal); identificados pelo diretório do grupo, exato.
OLINDA_DATASETS = (PIX_DATASET, SCR_SUBREGIAO_DATASET)


def _norm_col(col_name: str) -> str:
    s = unicodedata.normalize("NFKD", col_name)
    s = s.encode("ascii", "ignore").decode("ascii")
    # Preserve '+' for compound verbetes like '461+467+468'
    return re.sub(r"[^a-z0-9+]+", "_", s.lower()).strip("_")


def _parse_verbete(col_str: str) -> tuple[str, str]:
    """Separa codigo e nome de uma coluna de verbete ESTBAN ja normalizada.

    "verbete_110_disponibilidades" -> ("110", "disponibilidades")
    "461+467+468_outras" -> ("461+467+468", "outras")
    "verbete_141_corresp_exterior_+_verbete_142_corresp_pais"
        -> ("141+142", "corresp_exterior+corresp_pais")
    """
    codigos, nomes = [], []
    for parte in col_str.split("+"):
        m = re.fullmatch(r"_*(?:verbete_)?(\d{3})(?:_(.*?))?_*", parte)
        if not m:
            return col_str, ""
        codigos.append(m.group(1))
        if m.group(2):
            nomes.append(m.group(2))
    return "+".join(codigos), "+".join(nomes)


logger = logging.getLogger(__name__)

# Encoding declarado por dataset (igual em todos os membros do ZIP). Decodificacao
# estrita: byte invalido vira erro contado do membro, nunca U+FFFD.
ENCODINGS = {
    SCR_DATASET: "utf-8",
    **dict.fromkeys(ESTBAN_DATASETS, "latin-1"),
    "cosif": "cp1252",
}
#: Particao do cosif: um Parquet por segmento e mes (``write_group``).
COSIF_PARTITION_KEYS = ["segmento", "ano", "mes"]
#: Versao gravada em cada membro do grupo do cosif; suba-a quando mudar o que decide o
#: grupo de um membro (segmento, mes, nome do grupo) ou o filtro de membros: o build
#: sem mudanca so confere sha256 e versoes, nunca recalcula o destino. A versao do
#: esquema de colunas e a do contrato (``contrato("cosif").version``).
COSIF_CONVERTER_VERSION = "2"
CONTRACTS_PACKAGE = "bcb_microdados_fetcher"
CONTRACTS_DIR = "contratos"
CONTRACT_SUFFIX = ".columns.toml"
_CHUNK = 1 << 20
_CONVERTER = f"bcb-microdados-fetcher {__version__}"


@cache
def contrato(dataset_id: str) -> DataContract:
    """Contrato de colunas empacotado de ``dataset_id`` (em cache).

    O contrato é ``contratos/<dataset_id>.columns.toml`` dentro do pacote, lido por
    :mod:`importlib.resources` para valer também a partir de uma wheel.

    Raises:
        FileNotFoundError: O dataset não tem contrato empacotado.
        ContratoInvalido: O contrato quebra as regras de um contrato tipado.
    """
    resource = (
        resources.files(CONTRACTS_PACKAGE)
        / CONTRACTS_DIR
        / f"{dataset_id}{CONTRACT_SUFFIX}"
    )
    if not resource.is_file():
        raise FileNotFoundError(
            f"sem contrato de colunas empacotado para {dataset_id!r}"
        )
    return DataContract.from_toml(resource.read_text(encoding="utf-8"))


def _uma_linha(exc: BaseException, limite: int = 900) -> str:
    """A mensagem de erro em uma linha, sem perder a coluna e os exemplos do motor.

    O motor lista a coluna, a contagem e os exemplos nas linhas depois da primeira;
    ficar só com a primeira esconderia qual coluna quebrou.
    """
    partes = [linha.strip() for linha in str(exc).splitlines() if linha.strip()]
    texto = " ".join(partes) if partes else repr(exc)
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def _aviso(arquivo: str, falhas: dict[str, int]) -> str:
    """Aviso de valores que não casaram com o tipo e viraram nulo (dentro do limite)."""
    colunas = ", ".join(f"{c}: {n}" for c, n in sorted(falhas.items()))
    return f"{arquivo}: valores fora do tipo do contrato viraram nulo ({colunas})"


def _avisar(res: ConvertResult, arquivo: str, falhas: dict[str, int]) -> None:
    """Registra em ``res.warnings`` as falhas de cast que o contrato tolerou."""
    if falhas := {c: n for c, n in falhas.items() if n}:
        aviso = _aviso(arquivo, falhas)
        logger.warning(aviso)
        res.warnings.append(aviso)


def _c1_passthrough(err: UnicodeError) -> tuple[str, int]:
    """Bytes que o cp1252 deixa indefinidos (0x81, 0x8D, 0x8F, 0x90, 0x9D) viram o
    caractere C1 de mesmo codigo (mapeamento latin-1): sem perda e sem U+FFFD."""
    # ``codecs.register_error`` entrega ``UnicodeError``; aqui so chega
    # ``UnicodeDecodeError`` (o handler e do decodificador).
    assert isinstance(err, UnicodeDecodeError)
    if err.encoding.lower() not in ("cp1252", "charmap"):  # CPython: "charmap"
        raise err
    return "".join(chr(b) for b in err.object[err.start : err.end]), err.end


codecs.register_error("quantilica_c1", _c1_passthrough)


def _transcode_to_utf8(source, dest: Path, encoding: str) -> None:
    """Copia ``source`` (binario) para ``dest`` em UTF-8, em blocos, estrito."""
    enc = encoding.lower()
    errors = "quantilica_c1" if enc in ("cp1252", "windows-1252") else "strict"
    codec = "utf-8-sig" if enc in ("utf-8", "utf8") else encoding
    decoder = codecs.getincrementaldecoder(codec)(errors=errors)
    with open(dest, "w", encoding="utf-8", newline="") as out:
        while chunk := source.read(_CHUNK):
            out.write(decoder.decode(chunk))
        out.write(decoder.decode(b"", final=True))


def _csv_member_names(path: Path) -> list[str] | None:
    """Nomes dos CSVs do ZIP; ``None`` quando ``path`` nao e um ZIP."""
    with open(path, "rb") as f:
        if not f.read(4).startswith(b"PK"):
            return None
    with zipfile.ZipFile(path) as zf:
        return [
            i.filename
            for i in zf.infolist()
            if not i.is_dir() and ".csv" in i.filename.lower()
        ]


@contextmanager
def _member_as_utf8(path: Path, name: str | None, encoding: str) -> Iterator[Path]:
    """CSV de um membro (ou do proprio arquivo) em UTF-8 num temporario (streaming)."""
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
    ) as tmp:
        dest = Path(tmp) / "membro.csv"
        if name is None:
            with open(path, "rb") as fh:
                _transcode_to_utf8(fh, dest, encoding)
        else:
            with zipfile.ZipFile(path) as zf, zf.open(name) as fh:
                _transcode_to_utf8(fh, dest, encoding)
        yield dest


def _iter_members(raw_file: Path, *, require_zip: bool = False) -> list[str | None]:
    """Membros: nomes do ZIP, ``[None]`` para CSV solto, ``[]`` se ignorado.

    Com ``require_zip``, um arquivo ``.zip`` sem a assinatura ``PK`` (vazio, ou uma
    página HTML baixada no lugar) é ``BadZipFile``, não um arquivo ignorado.
    """
    names = _csv_member_names(raw_file)
    if names is not None:
        return list(names)
    if raw_file.suffix.lower() in (".csv", ".txt"):
        return [None]
    if require_zip and raw_file.suffix.lower() == ".zip":
        raise zipfile.BadZipFile(
            f"{raw_file.name} nao tem a assinatura de ZIP (PK): "
            f"{raw_file.stat().st_size} bytes, vazio ou nao e um ZIP"
        )
    return []


def _preamble_skip(csv_path: Path, prefixes: tuple[str, ...]) -> int:
    """Linhas de preambulo antes do cabecalho (prefixos), olhando as 15 primeiras."""
    with open(csv_path, encoding="utf-8", newline="") as fh:
        for idx, line in enumerate(fh):
            if idx >= 15:
                break
            if any(line.strip().startswith(p) for p in prefixes):
                return idx
    return 0


#: prefixos que marcam a linha de cabecalho do COSIF (o preambulo vem antes dela)
_COSIF_HEADER_PREFIXES = ("#DATA_BASE", "#DATA", "DATA;", "DATA_BASE", "#")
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
        names = _csv_member_names(raw_file)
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


def _scan(csv_path: Path, *, skip_rows: int = 0) -> pl.LazyFrame:
    """CSV do bruto (UTF-8, ponto e vírgula) inteiro como texto: o contrato tipa."""
    return pl.scan_csv(
        csv_path,
        separator=";",
        skip_rows=skip_rows,
        infer_schema=False,
        encoding="utf8",
    )


def _first_value(lf: pl.LazyFrame, col: str) -> Any:
    return lf.select(pl.col(col).first()).collect().item()


def _achar(colunas: Sequence[str], nome: str) -> str | None:
    """A coluna do cabeçalho que casa com ``nome`` (sem caixa, acento nem pontuação)."""
    chave = chave_de_casamento(nome)
    return next((c for c in colunas if chave_de_casamento(c) == chave), None)


def _em_sigilo(coluna: str | None) -> pl.Expr:
    """``em_sigilo`` do SCR: ``"S"`` quando o número de operações é ``-1``.

    A fonte grava ``-1`` em ``numero_de_operacoes`` quando o recorte tem poucas
    operações (sigilo estatístico). O contrato transforma o ``-1`` em nulo; esta coluna
    guarda a informação de que o nulo é sigilo.
    """
    if coluna is None:
        return pl.lit("N").alias("em_sigilo")
    return (
        pl.when(pl.col(coluna).str.strip_chars() == "-1")
        .then(pl.lit("S"))
        .otherwise(pl.lit("N"))
        .alias("em_sigilo")
    )


def _registrada(
    dataset_dir: Path,
    key: str,
    digest: str,
    tipado: DataContract,
    layout_version: int = LAYOUT_VERSION,
) -> bool:
    """Se ``key`` já está no lake com este sha256, em qualquer partição ``ano=/mes=``.

    O mesmo teste de ``LakeWriter.is_current`` (``origin_matches``), sem precisar da
    partição, que só se conhece lendo os dados: lista as pastas que têm um Parquet
    dessa chave e confere o rodapé de cada uma (sha256, layout e o contrato tipado:
    versão e sha256 do TOML). Só diretório e rodapé do lake.
    """
    pattern = f"ano=*/mes=*/{glob.escape(key)}*.parquet"
    pastas = sorted({p.parent for p in dataset_dir.glob(pattern)})
    return any(
        origin_matches(
            d,
            key,
            digest,
            layout_version=layout_version,
            contract_version=tipado.version,
            contract=tipado,
        )
        for d in pastas
    )


def _em_dia(writer: LakeWriter, key: str, raw_file: Path) -> bool:
    """Se o lake do ``writer`` já tem ``key`` deste bruto (sempre falso com force)."""
    if writer.force:
        return False
    return _registrada(
        writer.dataset_dir,
        key,
        sha256_file(raw_file),
        contrato(writer.descriptor.dataset_id),
        writer.descriptor.layout_version,
    )


def _drop_superseded(
    dataset_dir: Path, raw_file: Path, keep: set[str], dataset_id: str
) -> list[Path]:
    """Apaga o Parquet que uma versao anterior do mesmo bruto gravou com outra chave.

    A chave do Parquet vem do nome do bruto e do membro: o BCB trocou o formato de
    alguns meses (``x@2023.csv`` virou ``x@2026.zip``), e a chave passou de ``x`` para
    ``x__x_csv``. A versao nova escreve a chave nova na mesma particao e o Parquet da
    chave antiga ficaria em duplicidade (``versao_duplicada``) com a origem superada.
    So sai o Parquet por membro deste dataset, de um bruto de mesma ``file_key`` (chave
    sem extensao e sem carimbo), cuja chave nao esta em ``keep`` (as chaves de todos os
    membros do bruto vigente). Devolve o que apagou.
    """
    base = file_key(raw_file).lower()
    gone = []
    for path in sorted(dataset_dir.glob(f"ano=*/mes=*/{glob.escape(base)}*.parquet")):
        stem = path.stem
        if stem in keep or not (stem == base or stem.startswith(f"{base}__")):
            continue
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            logger.warning("%s: %s ilegivel; mantido", dataset_id, path)
            continue
        if (
            meta.get("quantilica.source_id") != SOURCE_ID
            or meta.get("quantilica.dataset_id") != dataset_id
            or META_MEMBERS in meta
            or meta.get("quantilica.file_key") != stem
        ):
            continue
        path.unlink()
        gone.append(path)
        logger.warning(
            "%s: %s de versao anterior de %s removido", dataset_id, path, raw_file.name
        )
    return gone


def _convert_members(
    raw_file: Path,
    writer: LakeWriter,
    res: ConvertResult,
    label: str,
    encoding: str,
    build,
) -> None:
    """Converte cada membro com chave composta zip+membro (sem pular os demais).

    ``build(csv_path, member_name)`` devolve ``(lazyframe, partitions)`` ou ``None``.
    """
    # CSV solto já no lake: nem abre o arquivo para saber que não é um ZIP. Só vale
    # para .csv/.txt: o Parquet de um ZIP gravado com a chave do próprio ZIP (layout
    # anterior) não pode dar o ZIP por convertido, os membros ainda faltam.
    try:
        if raw_file.suffix.lower() in (".csv", ".txt") and _em_dia(
            writer, composite_file_key(raw_file, None).lower(), raw_file
        ):
            res.skipped += 1
            return
    except OSError as exc:
        logger.debug("%s %s: sha256 indisponível (%s)", label, raw_file.name, exc)
    try:
        members = _iter_members(raw_file)
    except (OSError, zipfile.BadZipFile) as exc:
        res.errors.append(f"{label} {raw_file.name}: ZIP ilegivel: {exc}")
        return
    for name in members:
        shown = name or raw_file.name
        key = composite_file_key(raw_file, name).lower()
        try:
            # Membro já no lake: não transcodifica nem monta o plano de leitura.
            if _em_dia(writer, key, raw_file):
                res.skipped += 1
                continue
            with _member_as_utf8(raw_file, name, encoding) as csv_path:
                built = build(csv_path, shown)
                if built is None:
                    continue
                lf, partitions = built
                tipado = contrato(writer.descriptor.dataset_id)
                if writer.is_current(
                    raw_file,
                    partitions=partitions,
                    file_key_name=key,
                    contract=tipado,
                ):
                    res.skipped += 1
                    continue
                written = writer.write_polars(
                    lf,
                    src=raw_file,
                    partitions=partitions,
                    file_key_name=key,
                    contract=tipado,
                    converter=_CONVERTER,
                )
            if written.status == "skipped":
                res.skipped += 1
            else:
                res.converted += 1
                _avisar(res, shown, written.cast_nulls)
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {label} {shown} em {raw_file.name}: "
                f"{_uma_linha(exc)}"
            )


def _extract_year_month(val: Any) -> tuple[int, int]:
    """Extract (year, month) from date string, integer, or filename."""
    s = str(val or "").strip()
    # Match YYYY-MM or YYYYMM
    m = re.search(r"(\d{4})[-_]?(\d{2})", s)
    if m:
        return int(m.group(1)), int(m.group(2))
    # Fallback to year only
    y = re.search(r"(\d{4})", s)
    if y:
        return int(y.group(1)), 1
    return 2000, 1


_PERIODO = re.compile(r"(?<!\d)((?:19|20)\d{2})[-_]?(0[1-9]|1[0-2])(?!\d)")


def _periodo_do_nome(*nomes: str) -> tuple[int, int] | None:
    """``(ano, mes)`` do primeiro nome com ``AAAAMM`` ou ``AAAA-MM``, ou ``None``.

    Só vale a data inteira (mes de 01 a 12): sem ela não ha período a inferir, e
    quem chama deve falhar em vez de cair num ano padrão.
    """
    for nome in nomes:
        m = _PERIODO.search(nome.split("@")[0])  # o carimbo @AAAAMMDD não é período
        if m:
            return int(m.group(1)), int(m.group(2))
    return None


def _identify_cosif_segmento(filename: str) -> str:
    """Identify COSIF segment from filename or path."""
    name_upper = filename.upper()
    for slug, meta in COSIF_SEGMENTOS.items():
        sufixo = meta["sufixo"].upper()
        pasta = meta["pasta"].upper()
        if sufixo in name_upper or pasta in name_upper or slug.upper() in name_upper:
            return slug
    return "bancos"


#: o JSON de um mês sem linhas tem menos de 200 bytes; acima disto o arquivo tem dados
_OLINDA_VAZIO_MAX = 4096


def _olinda_vazio(path: Path) -> bool:
    """True se o JSON é ``{"value": []}``: o BCB ainda não publicou o mês.

    JSON ilegível não é mês vazio: quem converte o lê de novo e relata o erro.
    """
    if Path(path).stat().st_size > _OLINDA_VAZIO_MAX:
        return False
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except ValueError:
        return False
    return isinstance(payload, dict) and payload.get("value") == []


def _read_olinda(path: Path, dataset: str) -> tuple[pl.DataFrame, dict[str, int]]:
    """Lê o JSON ``{"value": [...]}`` de uma função OData do Olinda.

    Os valores entram com o tipo do JSON (número, texto); o contrato do dataset dá o
    nome e o tipo final. Os códigos IBGE do Pix, que a fonte publica como número, vão
    para texto com os zeros à esquerda (7 dígitos do município, 2 da UF). A partição
    ``ano``/``mes`` vem do próprio dado (``AnoMes``/``DATA_BASE``), precisa ser única
    no arquivo e sai das colunas: ela vive na pasta.

    Raises:
        ValueError: JSON sem ``value``, vazio, ou com mais de um mês.
    """
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("JSON do Olinda sem linhas em 'value'")
    df = pl.DataFrame(rows, infer_schema_length=None)
    if dataset == PIX_DATASET:
        period_col = "AnoMes"
        df = df.with_columns(
            pl.col("Municipio_Ibge").cast(pl.String).str.zfill(7),
            pl.col("Estado_Ibge").cast(pl.String).str.zfill(2),
        )
    else:
        period_col = "DATA_BASE"
    periods = df[period_col].unique().to_list()
    if len(periods) != 1:
        raise ValueError(f"arquivo com {len(periods)} períodos em {period_col}")
    ano, mes = _extract_year_month(periods[0])
    return df.drop(period_col), {"ano": ano, "mes": mes}


def _alias(dataset_id: str) -> str:
    """O ``alias`` do ``_dataset.json``: o id com ``-`` trocado por ``_``."""
    return dataset_id.replace("-", "_")


def _odata_do_arquivo(raw_file: Path) -> tuple[OlindaDataset, int | None] | None:
    """O conjunto e o ano de um bruto do Focus ou das taxas de juros.

    O conjunto vem da pasta do arquivo (o nome do dataset); o ano, do nome
    ``<dataset>_<AAAA>@<carimbo>.json`` (conjunto com data) ou, na dimensão,
    ``<dataset>@<carimbo>.json``. ``None`` para o que não é nenhum dos dois.
    """
    spec = OLINDA_ODATA_DATASETS.get(raw_file.parent.name)
    if spec is None or raw_file.suffix != ".json":
        return None
    chave = file_key(raw_file)
    if spec.key is None:
        return (spec, None) if chave == spec.dataset else None
    m = re.fullmatch(rf"{re.escape(spec.dataset)}_(\d{{4}})", chave)
    return (spec, int(m[1])) if m else None


#: partição do retrato: um Parquet por arquivo de posição, em ``ano=``/``mes=`` da data
#: da posição (o ``LakeWriter`` particiona pelo arquivo, nunca pelo valor da linha).
RETRATO_PARTITION_KEYS = ["ano", "mes"]


def _read_retrato(path: Path, spec: OlindaDataset, posicao: dt.date) -> pl.DataFrame:
    """Lê o JSON de um retrato, sem tirar coluna: ``Posicao`` vira ``data_posicao``.

    Raises:
        ValueError: sem linhas, ou com linha de posição diferente da do nome.
    """
    rows = read_rows(path)
    if not rows:
        raise ValueError("JSON do Olinda sem linhas em 'value'")
    df = pl.DataFrame(rows, infer_schema_length=None)
    campo = spec.posicao or ""
    if campo not in df.columns:
        raise ValueError(f"{path.name}: sem a coluna da posição {campo!r}")
    valores = df[campo].cast(pl.String).unique().to_list()
    esperado = posicao.strftime("%d/%m/%Y")
    if valores != [esperado]:
        raise ValueError(
            f"{path.name}: posição {sorted(map(str, valores))} em arquivo de {esperado}"
        )
    return df


def _ano_da_chave(valor: Any) -> int:
    """Ano de uma chave ``AAAA-MM-DD`` ou ``AAAA-MM`` (texto) ou de uma data."""
    return int(valor[:4]) if isinstance(valor, str) else int(valor.year)


def _read_odata(
    path: Path, spec: OlindaDataset, ano: int | None
) -> tuple[pl.DataFrame, dict[str, int]]:
    """Lê o JSON de um conjunto OData, sem tirar nem alterar nenhuma coluna.

    Os valores entram com o tipo do JSON; o contrato do dataset dá o nome (a fonte
    escreve ``baseCalculo`` e ``basecalculo`` conforme o ano; o casamento ignora a
    caixa) e o tipo final. A partição ``ano`` vem do nome do arquivo e precisa ser a
    de todas as linhas.

    Raises:
        ValueError: sem linhas, ou com linha fora do ano do arquivo.
    """
    rows = read_rows(path)
    if not rows:
        raise ValueError("JSON do Olinda sem linhas em 'value'")
    df = pl.DataFrame(rows, infer_schema_length=None)
    if ano is None:
        return df, {}
    assert spec.key is not None
    chave = next(
        (
            c
            for c in df.columns
            if chave_de_casamento(c) == chave_de_casamento(spec.key)
        ),
        None,
    )
    if chave is None:
        raise ValueError(f"{path.name}: sem a coluna de data {spec.key!r}")
    anos = df[chave].cast(pl.String).str.slice(0, 4).unique()
    if anos.len() != 1 or int(anos[0]) != ano:
        raise ValueError(
            f"{path.name}: linhas de {sorted(anos.cast(pl.String).to_list())} "
            f"em arquivo de {ano}"
        )
    return df, {"ano": ano}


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


def _scr_build(csv_path: Path, name: str) -> tuple[pl.LazyFrame, dict[str, int]] | None:
    """CSV mensal do SCR.data como texto, com ``em_sigilo``, e a particao.

    ``None`` para arquivo sem linhas. A particao vem da primeira ``data_base`` (na falta
    da coluna, do nome do membro).
    """
    lf = _scan(csv_path)
    if lf.head(1).collect().height == 0:
        return None
    cols = lf.collect_schema().names()
    data_base = _achar(cols, "data_base")
    if data_base is not None:
        ano, mes = _extract_year_month(_first_value(lf, data_base))
    else:
        ano, mes = _extract_year_month(name)
    lf = lf.with_columns(_em_sigilo(_achar(cols, "numero_de_operacoes")))
    return lf, {"ano": ano, "mes": mes}


def _estban_build(
    csv_path: Path, shown: str, raw_name: str
) -> tuple[pl.LazyFrame, dict[str, int]]:
    """CSV do ESTBAN como texto, em formato longo, e a particao ``ano``/``mes``.

    A fonte e larga (uma coluna ``VERBETE_<codigo>_<nome>`` por conta); o formato longo
    tem uma linha por conta, com ``codigo_verbete``, ``nome_verbete``, ``valor`` e
    ``simbolo_moeda``. Um membro sem linhas (so o cabecalho) da um quadro vazio com as
    mesmas colunas.

    Raises:
        ValueError: membro sem linhas e sem ``AAAAMM`` no nome do membro nem do bruto.
    """
    skip = _preamble_skip(csv_path, ("#DATA_BASE", "#DATA", "DATA_BASE", "#"))
    lf = _scan(csv_path, skip_rows=skip)
    lf = lf.rename(
        {c: _norm_col(c.lstrip("#").strip()) for c in lf.collect_schema().names()}
    )
    cols = lf.collect_schema().names()

    if "agencia" in cols:
        # A fonte antepoe um apóstrofo (marca de texto de planilha).
        lf = lf.with_columns(pl.col("agencia").str.strip_prefix("'").alias("agencia"))

    # Texto com espacos de preenchimento ("COMERCINHO      ").
    lf = lf.with_columns(pl.col(pl.String).str.strip_chars())
    # Contagem de agencias (so no arquivo por municipio): atributo da
    # linha, nao verbete; sem isto viravam verbete_codigo "agen_*".
    dim_candidates = {
        "data_base",
        "cnpj",
        "nome_instituicao",
        "agencia",
        "codmun",
        "municipio",
        "uf",
        "codmun_ibge",
        "agen_esperadas",
        "agen_processadas",
    }
    id_cols = [c for c in cols if c in dim_candidates]
    verbete_cols = [c for c in cols if c not in dim_candidates]

    primeiro = _first_value(lf, "data_base") if "data_base" in cols else None
    if primeiro:
        ano, mes = _extract_year_month(primeiro)
    else:
        # Sem linhas não há data-base: o período vem do nome do
        # membro e, na falta dele, do nome do bruto. Sem data em
        # nenhum dos dois não se adivinha a partição.
        periodo = _periodo_do_nome(shown, raw_name)
        if periodo is None:
            raise ValueError(
                "membro sem linhas e sem AAAAMM no nome do membro "
                "nem do bruto: partição não inferida"
            )
        ano, mes = periodo
    partitions = {"ano": ano, "mes": mes}
    moeda = pl.lit(moeda_for_date(ano, mes)).alias("simbolo_moeda")

    if verbete_cols:
        parsed = {v: _parse_verbete(v) for v in verbete_cols}
        lf_long = lf.unpivot(
            index=id_cols,
            on=verbete_cols,
            variable_name="verbete_col",
            value_name="valor",
        )
        lf_final = lf_long.with_columns(
            pl.col("verbete_col")
            .replace_strict(
                {k: v[0] for k, v in parsed.items()},
                return_dtype=pl.Utf8,
            )
            .alias("codigo_verbete"),
            pl.col("verbete_col")
            .replace_strict(
                {k: v[1] for k, v in parsed.items()},
                return_dtype=pl.Utf8,
            )
            .alias("nome_verbete"),
            moeda,
        ).drop("verbete_col")
    else:
        lf_final = lf.with_columns(
            pl.lit(None, dtype=pl.String).alias("codigo_verbete"),
            pl.lit(None, dtype=pl.String).alias("nome_verbete"),
            pl.lit(None, dtype=pl.String).alias("valor"),
            moeda,
        )
    return lf_final, partitions


class BcbMicrodadosLakeConverter:
    """Universal Hive Lake converter for BCB SCR, ESTBAN, and COSIF datasets."""

    def __init__(self, source_id: str = SOURCE_ID) -> None:
        self.source_id = source_id

    def datasets(self) -> list[str]:
        """Return available dataset identifiers."""
        return list(DATASETS)

    def convert(
        self,
        input_dir: Path,
        lake_dir: Path,
        *,
        datasets: Sequence[str] | None = None,
        force: bool = False,
    ) -> ConvertResult:
        res = ConvertResult()
        input_path = Path(input_dir)
        lake_path = Path(lake_dir)

        if not input_path.exists():
            return res

        target_datasets = set(datasets or DATASETS)

        # Initialize writers
        writers: dict[str, LakeWriter] = {}
        for olinda_ds in OLINDA_DATASETS:
            if olinda_ds in target_datasets:
                writers[olinda_ds] = LakeWriter(
                    lake_path / self.source_id / olinda_ds,
                    DatasetDescriptor(
                        source_id=self.source_id,
                        dataset_id=olinda_ds,
                        alias=_alias(olinda_ds),
                        partition_keys=["ano", "mes"],
                        partition_types=partition_types_for(["ano", "mes"]),
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
        for odata_ds in ODATA_DATASETS:
            if odata_ds in target_datasets:
                spec_ds = OLINDA_ODATA_DATASETS[odata_ds]
                if spec_ds.modo == MODO_RETRATO:
                    keys = list(RETRATO_PARTITION_KEYS)
                else:
                    keys = [] if spec_ds.key is None else ["ano"]
                writers[odata_ds] = LakeWriter(
                    lake_path / self.source_id / odata_ds,
                    DatasetDescriptor(
                        source_id=self.source_id,
                        dataset_id=odata_ds,
                        alias=_alias(odata_ds),
                        partition_keys=keys,
                        partition_types=partition_types_for(keys),
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
        for mensal_ds in (SCR_DATASET, *ESTBAN_DATASETS):
            if mensal_ds in target_datasets:
                writers[mensal_ds] = LakeWriter(
                    lake_path / self.source_id / mensal_ds,
                    DatasetDescriptor(
                        source_id=self.source_id,
                        dataset_id=mensal_ds,
                        alias=_alias(mensal_ds),
                        partition_keys=["ano", "mes"],
                        partition_types=partition_types_for(["ano", "mes"]),
                        schema_version=SCHEMA_VERSION,
                    ),
                    force=force,
                )
        if "cosif" in target_datasets:
            writers["cosif"] = LakeWriter(
                lake_path / self.source_id / "cosif",
                DatasetDescriptor(
                    source_id=self.source_id,
                    dataset_id="cosif",
                    alias="cosif",
                    partition_keys=COSIF_PARTITION_KEYS,
                    partition_types=partition_types_for(COSIF_PARTITION_KEYS),
                    schema_version=SCHEMA_VERSION,
                ),
                force=force,
            )

        # Find current raw files
        all_raw_files = [f for f in input_path.rglob("*") if f.is_file()]
        # ``select_current`` devolve o mesmo tipo que recebe; o TypeVar restrito a
        # ``PurePath`` faz o pyright ler ``PurePath``.
        active_files = cast("list[Path]", select_current(all_raw_files))

        # Formatos gemeos de uma mesma publicacao (x@D.csv e x@D.zip) ficam os dois:
        # um nao substitui o outro, entao a limpeza de chaves antigas nao se aplica.
        gemeos = {
            k
            for k, n in Counter(
                file_key(f).lower()
                for f in active_files
                if not f.name.endswith(".manifest.json")
            ).items()
            if n > 1
        }

        cosif_files: list[Path] = []
        for raw_file in active_files:
            # Sidecar de manifesto não é dado (nenhum ramo o convertia).
            if raw_file.name.endswith(".manifest.json"):
                continue
            fname = raw_file.name.lower()
            parent = raw_file.parent.name.lower()

            # 0a. Focus e taxas de juros (JSON por conjunto e ano): pasta do dataset
            if parent in OLINDA_ODATA_DATASETS:
                self._convert_odata(raw_file, writers, res)
            # 0. Olinda (JSON mensal): o dataset é a pasta do bruto
            elif parent in OLINDA_DATASETS:
                if parent in writers:
                    self._convert_olinda(raw_file, parent, writers[parent], res)
            # 1. SCR.data
            elif _e_scr(raw_file):
                if SCR_DATASET in writers:
                    self._convert_scr(raw_file, writers[SCR_DATASET], res)
            # 2. ESTBAN (uma pasta por dataset)
            elif parent in ESTBAN_DATASETS:
                if parent in writers:
                    self._convert_estban(raw_file, parent, writers[parent], res, gemeos)
            # 3. COSIF files
            elif (
                "cosif" in fname
                or "cosif" in parent
                or any(m["sufixo"].lower() in fname for m in COSIF_SEGMENTOS.values())
            ):
                if "cosif" in writers:
                    cosif_files.append(raw_file)

        # O cosif e agrupado por segmento e mes: so depois de ver todos os brutos.
        if cosif_files:
            _convert_cosif_groups(cosif_files, writers["cosif"], res)
        if "cosif" in writers:
            _report_legacy_cosif(writers["cosif"].dataset_dir, res)

        return res

    def _convert_olinda(
        self, raw_file: Path, dataset: str, writer: LakeWriter, res: ConvertResult
    ) -> None:
        """Converte o JSON mensal de uma função OData do Olinda."""
        try:
            if _em_dia(writer, file_key(raw_file), raw_file):
                res.skipped += 1
                return
            if _olinda_vazio(raw_file):
                logger.warning(
                    "%s %s: a API ainda não publicou este mês (value vazio); pulado",
                    dataset,
                    raw_file.name,
                )
                res.skipped += 1
                return
            df, partitions = _read_olinda(raw_file, dataset)
            tipado = contrato(dataset)
            if writer.is_current(raw_file, partitions=partitions, contract=tipado):
                res.skipped += 1
                return
            written = writer.write_polars(
                df,
                src=raw_file,
                partitions=partitions,
                contract=tipado,
                converter=_CONVERTER,
            )
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {dataset} {raw_file.name}: {_uma_linha(exc)}"
            )
            return
        if written.status == "skipped":
            res.skipped += 1
        else:
            res.converted += 1
            _avisar(res, raw_file.name, written.cast_nulls)

    def _convert_retrato(
        self,
        raw_file: Path,
        spec: OlindaDataset,
        writers: dict[str, LakeWriter],
        res: ConvertResult,
    ) -> None:
        """Converte o JSON de um retrato (uma posição) para a partição da data dela.

        Um Parquet por arquivo de posição, em ``ano=AAAA/mes=MM``; o retrato de outro
        dia é outro arquivo e não é tocado. ``data_posicao`` (``date``) vem da coluna
        ``Posicao`` das linhas, que precisa ser a data do nome do arquivo.
        """
        writer = writers.get(spec.dataset)
        if writer is None:  # dataset fora desta tarefa
            return
        posicao = data_do_retrato(spec, raw_file)
        if posicao is None:
            res.errors.append(
                f"Erro ao converter {spec.dataset} {raw_file.name}: nome fora do "
                f"padrão {spec.dataset}_AAAA-MM-DD@AAAAMMDD.json (a data é a da "
                f"posição, coluna {spec.posicao}); retrato do formato antigo precisa "
                "ser renomeado, ver a página do dataset"
            )
            return
        partitions = {"ano": posicao.year, "mes": posicao.month}
        tipado = contrato(spec.dataset)
        try:
            if writer.is_current(raw_file, partitions=partitions, contract=tipado):
                res.skipped += 1
                return
            df = _read_retrato(raw_file, spec, posicao)
            written = writer.write_polars(
                df,
                src=raw_file,
                partitions=partitions,
                contract=tipado,
                converter=_CONVERTER,
            )
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {spec.dataset} {raw_file.name}: {_uma_linha(exc)}"
            )
            return
        if written.status == "skipped":
            res.skipped += 1
        else:
            res.converted += 1
            _avisar(res, raw_file.name, written.cast_nulls)

    def _convert_odata(
        self, raw_file: Path, writers: dict[str, LakeWriter], res: ConvertResult
    ) -> None:
        """Converte o JSON de um ano de um conjunto do Focus ou das taxas de juros."""
        spec_retrato = OLINDA_ODATA_DATASETS[raw_file.parent.name.lower()]
        if spec_retrato.modo == MODO_RETRATO:
            self._convert_retrato(raw_file, spec_retrato, writers, res)
            return
        achado = _odata_do_arquivo(raw_file)
        if achado is None:
            logger.warning("%s: nome fora do padrão do grupo; ignorado", raw_file)
            return
        spec, ano = achado
        writer = writers.get(spec.dataset)
        if writer is None:  # dataset fora desta tarefa
            return
        partitions = {} if ano is None else {"ano": ano}
        tipado = contrato(spec.dataset)
        try:
            if writer.is_current(raw_file, partitions=partitions, contract=tipado):
                res.skipped += 1
                return
            df, partitions = _read_odata(raw_file, spec, ano)
            written = writer.write_polars(
                df,
                src=raw_file,
                partitions=partitions,
                contract=tipado,
                converter=_CONVERTER,
            )
        except Exception as exc:
            res.errors.append(
                f"Erro ao converter {spec.dataset} {raw_file.name}: {_uma_linha(exc)}"
            )
            return
        if written.status == "skipped":
            res.skipped += 1
        else:
            res.converted += 1
            _avisar(res, raw_file.name, written.cast_nulls)

    def inventory(self, input_dir: Path) -> list[Planned]:
        """Um ``Planned`` por arquivo bruto: o dataset que ele alimenta, ou por que não.

        Segue a mesma divisão do ``convert``: as versões anteriores de um arquivo
        (``@AAAAMMDD`` menor) vêm como ``superado``; o que nenhum conjunto reivindica
        (documento, imagem, arquivo temporário) vem como ``nao_tabular``; o COSIF de um
        mês sem nenhuma linha de dados (só preâmbulo e cabeçalho, ou só a linha-aviso
        "NAO EXISTE DADOS PARA ESTE SEGMENTO") vem como ``vazio``, e também o JSON
        mensal do Olinda que o BCB ainda não publicou (``{"value": []}``). Os sidecars
        ``.manifest.json`` não são dados e ficam de fora.
        """
        input_path = Path(input_dir)
        arquivos = sorted(
            f
            for f in input_path.rglob("*")
            if f.is_file()
            and not f.name.endswith((".manifest.json", ".tmp"))
            and not f.name.startswith(".")
        )
        vigentes = set(cast("list[Path]", select_current(arquivos)))
        planned: list[Planned] = []
        for path in arquivos:
            if path not in vigentes:
                planned.append(Planned(path, skip_reason="superado"))
                continue
            dataset = _dataset_do_bruto(path)
            if dataset is None:
                planned.append(Planned(path, skip_reason="nao_tabular"))
            elif dataset == "cosif" and _cosif_is_header_only(path):
                # mes publicado so com cabecalho (ou so com a linha-aviso de
                # "sem dados"): nao ha o que converter
                planned.append(Planned(path, dataset=dataset, skip_reason="vazio"))
            elif dataset in OLINDA_DATASETS and _olinda_vazio(path):
                # o convert o pula; sem isto a auditoria cobraria um Parquet
                planned.append(Planned(path, dataset=dataset, skip_reason="vazio"))
            else:
                planned.append(Planned(path, dataset=dataset))
        return planned

    def _convert_scr(
        self, raw_file: Path, writer: LakeWriter, res: ConvertResult
    ) -> None:
        """Convert SCR.data files (annual ZIP or monthly CSV)."""
        _convert_members(
            raw_file, writer, res, "SCR", ENCODINGS[SCR_DATASET], _scr_build
        )

    def _convert_estban(
        self,
        raw_file: Path,
        dataset: str,
        writer: LakeWriter,
        res: ConvertResult,
        gemeos: frozenset[str] | set[str] = frozenset(),
    ) -> None:
        """Convert ESTBAN files (``dataset``: município ou agência) to long format.

        Um membro sem linhas (cabeçalho só) é gravado como Parquet vazio, com o
        esquema: o bruto vigente é isso, e sem o Parquet o arquivo ficaria sem
        cobertura e o Parquet da versão anterior, superado, sem ser substituído.
        Depois de gravar, o Parquet que uma versão anterior do mesmo bruto deixou
        com outra chave (CSV solto que virou ZIP) é removido.
        """
        try:
            members = _iter_members(raw_file)
        except (OSError, zipfile.BadZipFile) as exc:
            res.errors.append(f"ESTBAN {raw_file.name}: ZIP ilegivel: {exc}")
            return

        keep = {composite_file_key(raw_file, n).lower() for n in members}
        limpar = file_key(raw_file).lower() not in gemeos
        erros_antes = len(res.errors)
        # Se algum membro do bruto está ou foi gravado no dataset.
        tocado = False
        digest = None
        for name in members:
            shown = name or raw_file.name
            key = composite_file_key(raw_file, name).lower()
            try:
                # Membro já no lake (município ou agência, em qualquer partição):
                # não transcodifica nem lê. Se está no dataset de outra tarefa, não
                # é desta (como no caminho completo, que o ignora sem contar).
                if not writer.force:
                    digest = digest or sha256_file(raw_file)
                    if _registrada(
                        writer.dataset_dir,
                        key,
                        digest,
                        contrato(dataset),
                        writer.descriptor.layout_version,
                    ):
                        res.skipped += 1
                        tocado = True
                        continue
                with _member_as_utf8(raw_file, name, ENCODINGS[dataset]) as csv_path:
                    lf_final, partitions = _estban_build(csv_path, shown, raw_file.name)
                    tocado = True
                    tipado = contrato(dataset)
                    if writer.is_current(
                        raw_file,
                        partitions=partitions,
                        file_key_name=key,
                        contract=tipado,
                    ):
                        res.skipped += 1
                        continue
                    written = writer.write_polars(
                        lf_final,
                        src=raw_file,
                        partitions=partitions,
                        file_key_name=key,
                        contract=tipado,
                        converter=_CONVERTER,
                    )
                if written.status == "skipped":
                    res.skipped += 1
                else:
                    res.converted += 1
                    _avisar(res, shown, written.cast_nulls)
            except Exception as exc:
                res.errors.append(
                    f"Erro ao converter ESTBAN {shown} em {raw_file.name}: "
                    f"{_uma_linha(exc)}"
                )

        # Só depois de todos os membros do bruto no lake, sem erro: um membro que
        # falhou ainda pode precisar do Parquet da versão anterior. Vale também na
        # reexecução, em que cada membro já está no lake e o laço acima só pula.
        if limpar and tocado and len(res.errors) == erros_antes:
            _drop_superseded(writer.dataset_dir, raw_file, keep, dataset)


@dataclass(frozen=True)
class CosifInfo:
    """Onde um membro do cosif cai: segmento e mes do grupo ``cosif_<seg>_<AAAAMM>``."""

    segmento: str
    ano: int
    mes: int


def _cosif_build(csv_path: Path, name: str) -> tuple[pl.LazyFrame, CosifInfo] | None:
    """Le o CSV do cosif (UTF-8) como texto e devolve o ``LazyFrame`` e a particao.

    As variantes de cabecalho da fonte (``DATA`` ou ``#DATA_BASE``, ``COD_CONGL`` ou
    ``COD.CONGLOMERADO``...) chegam ao contrato com o mesmo nome. ``None`` para
    arquivo sem linhas ou marcador de mes sem dados.
    """
    skip = _preamble_skip(csv_path, _COSIF_HEADER_PREFIXES)
    lf = _scan(csv_path, skip_rows=skip)
    if lf.head(1).collect().height == 0:
        return None

    col_map = {}
    for c in lf.collect_schema().names():
        norm = _norm_col(c.lstrip("#").strip())
        if norm in ("data", "data_base"):
            col_map[c] = "data_base"
        elif norm in ("nome_instituicao", "nomeinstituicao"):
            col_map[c] = "nome_instituicao"
        elif norm in ("nome_conta", "nomeconta"):
            col_map[c] = "nome_conta"
        elif norm in ("cod_congl", "cod_conglomerado"):
            col_map[c] = "cod_congl"
        elif norm in ("nome_congl", "nome_conglomerado"):
            col_map[c] = "nome_congl"
        else:
            col_map[c] = norm
    lf = lf.rename(col_map)
    cols = lf.collect_schema().names()

    # Layout de largura fixa (conglomerados 2007-2010): texto com espacos de
    # preenchimento e SALDO com espaco no lugar do sinal (" 0000...,18").
    lf = lf.with_columns(pl.col(pl.String).str.strip_chars())

    segmento = _identify_cosif_segmento(name)
    if "data_base" in cols:
        primeiro = _first_value(lf, "data_base")
        # Marcador de mes sem dados (consorcios 2009-2010): uma linha so,
        # "200901 **** NAO EXISTE DADOS PARA ESTE SEGMENTO DATA**** H".
        if "NAO EXISTE DADOS" in str(primeiro).upper():
            return None
        ano, mes = _extract_year_month(primeiro)
    else:
        ano, mes = _extract_year_month(name)

    plano = "cosif_2025" if ano >= 2025 else "cosif_1988"
    if "conta" in cols and plano == "cosif_1988":
        # L8: comeca com '00' e tem 10 digitos no plano antigo
        lf = lf.with_columns(
            pl.when(
                pl.col("conta").str.starts_with("00")
                & (pl.col("conta").str.len_chars() == 10)
            )
            .then(pl.col("conta").str.slice(2))
            .otherwise(pl.col("conta"))
            .alias("conta")
        )

    lf = lf.with_columns(
        pl.lit(moeda_for_date(ano, mes)).alias("simbolo_moeda"),
        pl.lit(plano).alias("plano_contas"),
    )
    return lf, CosifInfo(segmento, ano, mes)


def _head_as_utf8(
    path: Path, name: str | None, encoding: str, limit: int, dest: Path
) -> bool:
    """Grava em ``dest`` o inicio do CSV em UTF-8, cortado na ultima quebra de linha.

    Devolve ``True`` se leu o arquivo inteiro (nao cortou nada).
    """
    enc = encoding.lower()
    errors = "quantilica_c1" if enc in ("cp1252", "windows-1252") else "strict"
    codec = "utf-8-sig" if enc in ("utf-8", "utf8") else encoding
    decoder = codecs.getincrementaldecoder(codec)(errors=errors)

    def read(fh) -> tuple[str, bool]:
        raw = fh.read(limit + 1)
        whole = len(raw) <= limit
        text = decoder.decode(raw[:limit], final=whole)
        if not whole:
            text = text[: text.rfind("\n") + 1]
        return text, whole

    if name is None:
        with open(path, "rb") as fh:
            text, whole = read(fh)
    else:
        with zipfile.ZipFile(path) as zf, zf.open(name) as fh:
            text, whole = read(fh)
    dest.write_text(text, encoding="utf-8", newline="")
    return whole


_PEEK_LIMITS = (1 << 16, 1 << 21)


def _cosif_peek(raw_file: Path, name: str | None, shown: str) -> CosifInfo | None:
    """Segmento, mes e esquema de um membro lendo so o inicio do arquivo.

    E o que decide o grupo do membro antes de qualquer decodificacao completa. Usa
    o mesmo ``_cosif_build`` da conversao, sobre o inicio do CSV; se o inicio nao
    basta (so preambulo e cabecalho, ou erro de leitura), tenta um trecho maior e,
    por fim, o arquivo inteiro. ``None``: arquivo vazio ou mes sem dados.
    """
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("QUANTILICA_LAKE_SCRATCH") or None
    ) as tmp:
        head = Path(tmp) / "inicio.csv"
        for limit in _PEEK_LIMITS:
            whole = _head_as_utf8(raw_file, name, ENCODINGS["cosif"], limit, head)
            try:
                built = _cosif_build(head, shown)
            except Exception:
                if whole:
                    raise
                continue
            if built is not None:
                return built[1]
            if whole:
                return None
    with _member_as_utf8(raw_file, name, ENCODINGS["cosif"]) as csv_path:
        built = _cosif_build(csv_path, shown)
    return built[1] if built else None


@dataclass
class _CosifMember:
    raw_file: Path
    name: str | None
    shown: str
    key: str
    sha256: str
    info: CosifInfo


def _legacy_cosif_cleanup(
    dataset_dir: Path, members: Sequence[_CosifMember], dataset_id: str = "cosif"
) -> int:
    """Apaga os Parquets por membro do layout anterior (``segmento=/ano=/<chave>``).

    Cada membro publicado num grupo tinha, antes, o proprio Parquet em
    ``segmento=X/ano=AAAA/<chave>.parquet``, com a mesma chave de arquivo. So esse
    arquivo, escrito por este dataset e nao agrupado, e apagado: o grupo traz todas
    as linhas do membro (inclusive as de uma versao anterior do mesmo bruto, que ele
    substitui). Qualquer outro Parquet da pasta fica. Devolve quantos apagou.
    """
    removed = 0
    for m in members:
        legacy_dir = dataset_dir / f"segmento={m.info.segmento}" / f"ano={m.info.ano}"
        path = legacy_dir / f"{m.key}.parquet"
        if not path.is_file():
            continue
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            logger.warning("cosif: %s ilegivel; mantido", path)
            continue
        if (
            meta.get("quantilica.source_id") != SOURCE_ID
            or meta.get("quantilica.dataset_id") != dataset_id
            or META_MEMBERS in meta
        ):
            logger.warning("cosif: %s nao e um Parquet por membro deste dataset", path)
            continue
        path.unlink()
        removed += 1
    return removed


def _drop_stale_groups(directory: Path, keep: set[str], dataset_id: str) -> list[Path]:
    """Apaga, na pasta de um mes, os arquivos agrupados que nenhum grupo atual gera.

    Acontece quando o esquema de um membro muda e o grupo muda de chave: o arquivo
    com a chave antiga traria as mesmas linhas em duplicidade.
    """
    gone = []
    for path in sorted(directory.glob("*.parquet")):
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            continue
        if (
            meta.get("quantilica.source_id") == SOURCE_ID
            and meta.get("quantilica.dataset_id") == dataset_id
            and META_MEMBERS in meta
            and meta.get("quantilica.file_key") not in keep
        ):
            path.unlink()
            gone.append(path)
            logger.warning("cosif: grupo obsoleto %s removido", path)
    return gone


def _cosif_do_lake(
    raw_files: Sequence[Path], writer: LakeWriter, res: ConvertResult
) -> bool:
    """Decide só por sidecars e rodapés se o cosif já está em dia no lake.

    Para cada membro dos brutos (só o índice do ZIP é aberto), procura-o nos
    membros dos arquivos agrupados do lake com o sha256 e as versões de agora e
    confere cada arquivo agrupado com ``is_current_group`` (membros que o rodapé
    lista, sem órfãos), sem ``_cosif_peek`` nem transcodificação. Membro sem
    registro só entra se, olhado de perto, é vazio ou sem dados do mês; se tem
    dados (novo, ou mudou), ou qualquer coisa falha, devolve ``False`` com ``res``
    intacto e o caminho completo roda. Em caso de sucesso faz a mesma contagem e
    a mesma limpeza dele.
    """
    if writer.force:
        return False
    tipado = contrato("cosif")
    dataset_dir = writer.dataset_dir
    grupos: dict[Path, tuple[str, dict[str, dict[str, Any]]]] = {}
    por_chave: dict[str, list[Path]] = {}
    for path in sorted(dataset_dir.glob("segmento=*/ano=*/mes=*/*.parquet")):
        try:
            meta = footer_from_metadata(pq.ParquetFile(path).metadata)
        except Exception:
            return False
        if (
            meta.get("quantilica.source_id") != SOURCE_ID
            or meta.get("quantilica.dataset_id") != "cosif"
            or META_MEMBERS not in meta
        ):
            continue
        entradas = json.loads(meta[META_MEMBERS])
        grupos[path] = (meta.get("quantilica.file_key", ""), entradas)
        for key in entradas:
            por_chave.setdefault(key, []).append(path)

    brutos: dict[str, tuple[Path, str]] = {}  # chave -> (arquivo, sha256)
    sem_registro: list[tuple[Path, str | None, str]] = []
    try:
        for raw_file in sorted(raw_files):
            names = _iter_members(raw_file, require_zip=True)
            digest = sha256_file(raw_file) if names else ""
            for name in names:
                key = composite_file_key(raw_file, name).lower()
                destinos = por_chave.get(key, [])
                entrada = grupos[destinos[0]][1][key] if len(destinos) == 1 else None
                if (
                    entrada is not None
                    and entrada.get("origin_sha256") == digest
                    and entrada.get("contract_version") == tipado.version
                    and entrada.get("converter_version") == COSIF_CONVERTER_VERSION
                ):
                    brutos[key] = (raw_file, digest)
                elif destinos:
                    return False  # mudou ou está em mais de um arquivo
                else:
                    sem_registro.append((raw_file, name, name or raw_file.name))
        # Sem registro: só vale se não há dados do mês (vazio, "NAO EXISTE DADOS").
        for raw_file, name, shown in sem_registro:
            if _cosif_peek(raw_file, name, shown) is not None:
                return False
    except Exception:
        return False

    contados = 0
    conferidos: list[tuple[Path, str, dict[str, Any], list[str]]] = []
    for path, (group_key, entradas) in grupos.items():
        membros = [k for k in entradas if k in brutos]
        if not membros:
            continue
        try:
            rel = path.relative_to(dataset_dir).parts
            valores = dict(p.split("=", 1) for p in rel[:-1])
            partitions = {
                "segmento": valores["segmento"],
                "ano": int(valores["ano"]),
                "mes": valores["mes"],
            }
        except (ValueError, KeyError):
            return False
        if (
            list(valores) != COSIF_PARTITION_KEYS
            or partition_dir(dataset_dir, partitions) != path.parent
            or group_key != path.stem
        ):
            return False
        gm = [
            GroupMember(
                brutos[k][0], _nunca_lida, key=k, sha256=brutos[k][1], contract=tipado
            )
            for k in membros
        ]
        if not writer.is_current_group(
            group_key,
            gm,
            partitions=partitions,
            contract_version=tipado.version,
            converter_version=COSIF_CONVERTER_VERSION,
            prune=True,
        ):
            return False
        contados += len(gm)
        conferidos.append((path, group_key, partitions, membros))

    res.skipped += contados
    keep_por_pasta: dict[Path, set[str]] = {}
    for path, group_key, partitions, chaves in conferidos:
        keep_por_pasta.setdefault(path.parent, set()).add(group_key)
        _legacy_cosif_cleanup(
            dataset_dir,
            [
                _CosifMember(
                    brutos[k][0],
                    None,
                    "",
                    k,
                    brutos[k][1],
                    CosifInfo(partitions["segmento"], partitions["ano"], 0),
                )
                for k in chaves
            ],
        )
    for pasta, keep in keep_por_pasta.items():
        _drop_stale_groups(pasta, keep, "cosif")
    return True


def _nunca_lida() -> pl.LazyFrame:
    raise AssertionError("membro lido durante a checagem de grupo em dia")


def _convert_cosif_groups(
    raw_files: Sequence[Path], writer: LakeWriter, res: ConvertResult
) -> None:
    """Converte o cosif: um Parquet por segmento e mes (``write_group``).

    O membro de um ZIP so se sabe de que mes e segmento e depois de olhar o inicio
    dele (``_cosif_peek``); os membros do mesmo segmento e mes viram o grupo
    ``cosif_<segmento>_<AAAAMM>``. Todos os membros passam pelo mesmo contrato
    (``contratos/cosif.columns.toml``), entao as variantes de cabecalho da fonte
    (com ou sem ``ATRIBUTO``, ``AGENCIA``, ``REALIZAVEL ATE 3M``...) cabem num grupo so:
    a coluna que um membro nao traz fica nula. Com algum membro ilegivel, o grupo nao
    descarta os membros ausentes da lista (``prune=False``): nao se sabe a que grupo
    ele pertencia.
    """
    if _cosif_do_lake(raw_files, writer, res):
        return
    tipado = contrato("cosif")
    members: list[_CosifMember] = []
    inspection_failed = False
    for raw_file in sorted(raw_files):
        try:
            names = _iter_members(raw_file, require_zip=True)
            digest = sha256_file(raw_file) if names else ""
        except (OSError, zipfile.BadZipFile) as exc:
            res.errors.append(f"COSIF {raw_file.name}: ZIP ilegivel: {exc}")
            inspection_failed = True
            continue
        for name in names:
            shown = name or raw_file.name
            try:
                info = _cosif_peek(raw_file, name, shown)
            except Exception as exc:
                res.errors.append(
                    f"Erro ao converter COSIF {shown} em {raw_file.name}: "
                    f"{_uma_linha(exc)}"
                )
                inspection_failed = True
                continue
            if info is None:
                continue
            key = composite_file_key(raw_file, name).lower()
            members.append(_CosifMember(raw_file, name, shown, key, digest, info))

    by_month: dict[tuple[str, int, int], list[_CosifMember]] = {}
    for m in sorted(members, key=lambda m: m.key):
        by_month.setdefault((m.info.segmento, m.info.ano, m.info.mes), []).append(m)

    partitions_done: dict[Path, tuple[set[str], bool]] = {}
    # Uma conexão DuckDB para todos os grupos (``LakeWriter.session()``), em vez
    # de uma por grupo; fecha ao fim do laço, antes da limpeza.
    with writer.session():
        for (segmento, ano, mes), group in sorted(by_month.items()):
            group_key = f"cosif_{segmento}_{ano:04d}{mes:02d}"
            partitions = {"segmento": segmento, "ano": ano, "mes": f"{mes:02d}"}
            target = writer.dataset_dir / "/".join(
                f"{k}={v}" for k, v in partitions.items()
            )
            keep, ok = partitions_done.setdefault(target, (set(), True))
            keep.add(group_key)
            try:
                options = {
                    "partitions": partitions,
                    "contract_version": tipado.version,
                    "converter_version": COSIF_CONVERTER_VERSION,
                    "prune": not inspection_failed,
                }
                # Antes de decodificar qualquer CSV: o mes que ja esta no lake com os
                # mesmos brutos e o mesmo contrato e pulado sem tipar nada.
                leves = [
                    GroupMember(
                        m.raw_file,
                        _nunca_lida,
                        key=m.key,
                        sha256=m.sha256,
                        contract=tipado,
                    )
                    for m in group
                ]
                if writer.is_current_group(group_key, leves, **options):
                    res.skipped += len(group)
                else:
                    with ExitStack() as stack:
                        gm = [_group_member(m, stack, res) for m in group]
                        # O arquivo do mes tem um esquema so: a coluna do contrato que o
                        # membro nao traz (omitida dele) fica nula nas linhas dele.
                        written = writer.write_group(
                            group_key,
                            gm,
                            converter=_CONVERTER,
                            schema={
                                f.name: parse_type(f.tipo or "")
                                for f in tipado.fields
                                if f.name not in partitions
                            },
                            **options,
                        )
                    res.converted += len(written.written)
                    res.skipped += len(written.kept)
            except Exception as exc:
                partitions_done[target] = (keep, False)
                res.errors.append(
                    f"Erro ao converter COSIF {group_key}: {_uma_linha(exc)}"
                )
                continue
            _legacy_cosif_cleanup(writer.dataset_dir, group)
    if not inspection_failed:
        for target, (keep, ok) in partitions_done.items():
            if ok:
                _drop_stale_groups(target, keep, "cosif")


def _report_legacy_cosif(dataset_dir: Path, res: ConvertResult) -> None:
    """Lista, em ``errors``, os Parquets do layout antigo que sobraram.

    O layout anterior gravava ``segmento=X/ano=AAAA/<chave>.parquet`` direto na
    pasta do ano. O que a migracao nao substituiu (ZIP fora do bruto visto, mes sem
    dados, arquivo ilegivel ou de outro dataset, erro de leitura ou de gravacao) fica
    no lake e e listado, com o caminho, para o operador decidir; nada e apagado.
    """
    if not dataset_dir.is_dir():
        return
    for path in sorted(dataset_dir.glob("segmento=*/ano=*/*.parquet")):
        res.errors.append(
            f"cosif: Parquet do layout antigo (um por arquivo de origem, fora de "
            f"mes=) mantido; o ZIP de origem ({path.stem}) nao foi convertido nesta "
            "execucao (ausente do bruto visto, sem dados ou com erro acima) ou o "
            f"arquivo nao e deste dataset; apague a mao se for residuo: {path}"
        )


def _group_member(m: _CosifMember, stack: ExitStack, res: ConvertResult) -> GroupMember:
    """Membro do grupo, ja tipado pelo contrato do cosif.

    O CSV decodificado fica vivo na ``stack`` ate o grupo ser gravado. Valor que nao
    casa com o tipo vira nulo dentro do limite do contrato (e entra em
    ``res.warnings``); acima dele, ou com coluna que o contrato nao declara, o erro
    do motor sobe com a coluna e os exemplos.
    """
    csv_path = stack.enter_context(
        _member_as_utf8(m.raw_file, m.name, ENCODINGS["cosif"])
    )
    built = _cosif_build(csv_path, m.shown)
    if built is None:
        raise ValueError(f"{m.shown}: sem linhas na conversao completa")
    if built[1] != m.info:
        raise ValueError(f"{m.shown}: segmento ou mes mudaram na leitura")
    lf = built[0]
    if "data_base" in lf.collect_schema().names():
        # Um membro e um mes: so a primeira linha define a pasta, entao as
        # outras tem de concordar (senao o mes seria gravado na pasta errada).
        esperado = f"{m.info.ano:04d}{m.info.mes:02d}"
        meses = (
            lf.select(pl.col("data_base").str.slice(0, 6).drop_nulls().unique().sort())
            .collect()
            .to_series()
            .to_list()
        )
        if set(meses) != {esperado}:
            raise ValueError(
                f"{m.shown}: mais de uma data_base no mesmo arquivo "
                f"({len(meses)} meses: {', '.join(meses[:6])}); a primeira "
                f"linha e de {esperado}. Arquivo nao gravado"
            )
    tipado = contrato("cosif")
    try:
        conforme = conform_polars(lf, tipado, partition_keys=COSIF_PARTITION_KEYS)
    except TiposError as exc:
        raise ValueError(f"{m.shown}: {exc}") from exc
    _avisar(res, m.shown, dict(conforme.cast_nulls))
    return GroupMember(
        m.raw_file,
        conforme.data,
        key=m.key,
        sha256=m.sha256,
        contract=tipado,
        cast_nulls=conforme.cast_nulls,
        cast_report=conforme.cast_report,
        missing_columns=conforme.missing,
    )


converter = BcbMicrodadosLakeConverter()
