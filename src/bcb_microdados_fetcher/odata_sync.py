"""Sync incremental dos conjuntos OData do Olinda (Focus e taxas de juros).

Cada conjunto vira um arquivo JSON por ano da data-chave
(``expectativas-selic/expectativas-selic_2026@20261209.json``) ou, nas dimensões, um
arquivo só (``juros-parametros-consulta/juros-parametros-consulta@20261209.json``).
O carimbo ``@AAAAMMDD`` é o dia da coleta que mudou o conteúdo: a Olinda não manda
``Last-Modified``, então o fetcher só grava uma versão nova quando as linhas mudaram
(``latest_version`` acha a versão vigente de que a coleta parte) e as anteriores
ficam como estão. Sem mudança, o arquivo vigente é mantido, com a verificação do dia
registrada no sidecar.

O Olinda não manda ``ETag`` nem ``Last-Modified``, recusa ``HEAD`` e ``/$count`` e
fica lento no ``$skip`` profundo. Por isso a coleta é por intervalo da chave
(``quantilica.core.odata``): pede ``Data ge <início> and Data le <fim do ano>``, na
ordem da chave natural da linha, e continua da última chave vista.

- Ano fechado há mais de ``window_days`` dias, com arquivo verificado depois disso:
  congelado, sem consulta nenhuma.
- Ano corrente (ou recém-fechado): rebaixa só a janela, isto é, a partir de
  ``última chave guardada - window_days`` (as revisões retroativas caem nela), e
  troca no arquivo as linhas dessa janela. Conjunto pequeno (``window_days=None``)
  rebaixa o ano inteiro.
- O arquivo só é reescrito se o conteúdo mudou (a serialização é determinística: ordem
  por chave e linha). Sem mudança, o arquivo e o sha256 ficam como estão e o lake não
  reconverte; só o sidecar registra a nova verificação. É o que o detector de
  regeração do core (CSV) faz para os CSV, aqui sobre as linhas do JSON.
- Uma janela que volta vazia, ou muito menor do que já havia, é erro e não apaga
  nada: a fonte instável não esvazia o arquivo.
- Dois conjuntos não têm chave de data que a fonte filtre: as funções dos meios de
  pagamento (parâmetro "a partir de", sem ``$filter``/``$orderby``/``$skip``, e em
  ordem que varia por função) e o
  SICOR (ano e mês em texto, uma consulta por mês). Ver ``MODO_FUNCAO`` e
  ``MODO_ANO_MES`` em ``constants``. Em ambos o arquivo é o ano; a resposta que
  chega ao limite de linhas da consulta é erro (truncada), nunca arquivo.
- Um conjunto só publica a posição vigente e não guarda histórico (as agências,
  ``MODO_RETRATO``): o fetcher **acumula um retrato por data da posição**. O arquivo é
  ``agencias/agencias_<AAAA-MM-DD>@<carimbo>.json``, com a data lida da própria
  resposta (campo ``Posicao``, nunca o relógio) e o carimbo do dia da coleta que
  gravou aquela versão. Posição que já está no bruto com o mesmo conteúdo não grava
  nada (só a verificação do dia no sidecar); com conteúdo diferente vira versão nova
  daquele dia (outro carimbo; mesmo dia, o arquivo é reescrito); posição nova vira
  arquivo novo. O dia em que a coleta não roda deixa uma lacuna que a fonte não deixa
  recuperar, e uma lacuna não é erro: a coleta nunca procura posição que falta.
- Tudo é escrito num temporário e trocado de uma vez; uma interrupção no meio da
  paginação não deixa arquivo pela metade, e a execução seguinte recomeça a entrada
  (um ano de um conjunto), sem duplicar linha.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import os
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Literal, cast

from quantilica.core.exceptions import FetchError
from quantilica.core.lake import file_key, select_current
from quantilica.core.manifests import (
    MANIFEST_SIDECAR_SUFFIX,
    DownloadManifest,
    SourceMetadata,
    read_manifest_sidecar,
    write_manifest_sidecar,
)
from quantilica.core.odata import PageFetcher, iter_odata_key_pages
from quantilica.core.storage import stamp_filename

from .client import olinda_url
from .constants import (
    MODO_ANO_MES,
    MODO_FUNCAO,
    MODO_RETRATO,
    OLINDA_CONSULTA_MAXIMA,
    OLINDA_PAGE_SIZE,
    OlindaDataset,
)

logger = logging.getLogger(__name__)

__all__ = [
    "OLINDA_ODATA_PROTOCOL",
    "SyncOutcome",
    "SyncStatus",
    "data_do_retrato",
    "is_frozen",
    "latest_retrato",
    "latest_version",
    "read_rows",
    "retrato_filename",
    "vigente_da_entrada",
    "serialize_rows",
    "sync_olinda_entry",
]

#: valor de ``extra["protocol"]`` das entradas servidas por este módulo.
OLINDA_ODATA_PROTOCOL = "olinda-odata"
#: nome gravado em ``DownloadManifest.normalizer`` junto do ``content_sha256``.
NORMALIZER = "olinda-rows-v1"
#: abaixo desta fração das linhas que já havia na janela, a resposta é recusada.
_ENCOLHIMENTO_MINIMO = 0.8
_ENCOLHIMENTO_AMOSTRA = 50

SyncStatus = Literal[
    "created", "updated", "unchanged", "empty", "frozen", "verified-today"
]


@dataclass(frozen=True)
class SyncOutcome:
    """O que a coleta de uma entrada fez."""

    status: SyncStatus
    path: Path
    #: linhas do arquivo depois da coleta (0 se não há arquivo).
    rows: int = 0
    #: linhas baixadas da fonte nesta execução.
    fetched: int = 0
    #: primeira chave pedida (``None`` quando não houve consulta ou é dimensão).
    window_start: str | None = None
    pages: int = 0

    @property
    def changed(self) -> bool:
        """Se o arquivo foi criado ou reescrito."""
        return self.status in ("created", "updated")


def latest_version(path: Path) -> Path | None:
    """A versão mais recente de ``path`` na pasta (o mesmo arquivo, outro carimbo).

    Compara pela chave do arquivo (nome sem ``@carimbo`` nem extensão) e pelo
    carimbo; ``None`` se a pasta não tem nenhuma versão. ``path`` não precisa existir.
    """
    key = file_key(path)
    if not path.parent.is_dir():
        return None
    candidates = [
        p
        for p in path.parent.iterdir()
        if p.is_file()
        and p.suffix == path.suffix
        and not p.name.endswith((MANIFEST_SIDECAR_SUFFIX, ".tmp"))
        and file_key(p) == key
    ]
    # ``select_current`` devolve o mesmo tipo que recebe (``PurePath`` para o pyright).
    return max(cast("list[Path]", select_current(candidates)), default=None)


def retrato_filename(spec: OlindaDataset, posicao: dt.date, stamp: dt.date) -> str:
    """Nome do bruto do retrato de ``posicao``, coletado em ``stamp``.

    ``agencias_2026-12-23@20261225.json``: a gramática do identificador, com o token
    de data diária ``AAAA-MM-DD`` (a data da posição) e o carimbo do dia da coleta.
    """
    return stamp_filename(f"{spec.dataset}_{posicao.isoformat()}", "json", stamp)


def data_do_retrato(spec: OlindaDataset, path: Path) -> dt.date | None:
    """A data da posição no nome de um bruto de retrato (``None`` se não for um)."""
    achado = re.fullmatch(
        rf"{re.escape(spec.dataset)}_(\d{{4}}-\d{{2}}-\d{{2}})", file_key(path)
    )
    if achado is None or path.suffix != ".json":
        return None
    try:
        return dt.date.fromisoformat(achado[1])
    except ValueError:
        return None


def latest_retrato(pasta: Path, spec: OlindaDataset) -> Path | None:
    """A versão vigente do retrato de posição mais recente da ``pasta``.

    A posição mais recente é a de maior data no nome; dentro dela, a versão de maior
    carimbo. ``None`` se a pasta não tem nenhum retrato. Os nomes que não são de
    retrato (o ``agencias@AAAAMMDD.json`` do ensaio antigo) não contam.
    """
    if not pasta.is_dir():
        return None
    candidatos = [
        p
        for p in pasta.iterdir()
        if p.is_file()
        and not p.name.endswith((MANIFEST_SIDECAR_SUFFIX, ".tmp"))
        and data_do_retrato(spec, p) is not None
    ]
    vigentes = cast("list[Path]", select_current(candidatos))
    return max(
        vigentes,
        key=lambda p: (data_do_retrato(spec, p) or dt.date.min, p.name),
        default=None,
    )


def vigente_da_entrada(spec: OlindaDataset, path: Path) -> Path | None:
    """O arquivo vigente de que a coleta de ``path`` parte.

    Retrato: o da posição mais recente da pasta (o nome só se conhece depois da
    consulta). Os demais: a versão mais recente do mesmo arquivo (``latest_version``).
    """
    if spec.modo == MODO_RETRATO:
        return latest_retrato(path.parent, spec)
    return latest_version(path)


def read_rows(path: Path) -> list[dict[str, Any]]:
    """Linhas de ``value`` do JSON de um conjunto (``[]`` se o arquivo não existe)."""
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        raise FetchError(f"{path.name}: JSON sem lista em 'value'")
    return rows


def _sort_key(spec: OlindaDataset) -> Callable[[Mapping[str, Any]], tuple[str, str]]:
    def key(row: Mapping[str, Any]) -> tuple[str, str]:
        chave = str(row.get(spec.key, "")) if spec.key else ""
        return chave, json.dumps(row, ensure_ascii=False, sort_keys=True)

    return key


def serialize_rows(spec: OlindaDataset, rows: Sequence[Mapping[str, Any]]) -> bytes:
    """JSON determinístico do conjunto: ``{"value": [...]}`` com uma linha por linha.

    Ordem por chave e por conteúdo da linha, de modo que o mesmo conjunto de linhas
    gera sempre os mesmos bytes (e o mesmo sha256), qualquer que seja a ordem em que
    a fonte as devolveu.
    """
    ordered = sorted(rows, key=_sort_key(spec))
    body = ",\n".join(json.dumps(r, ensure_ascii=False) for r in ordered)
    return f'{{"value":[\n{body}\n]}}\n'.encode()


def _year_bounds(spec: OlindaDataset, year: int) -> tuple[str, str]:
    if spec.monthly_key:
        return f"{year}-01", f"{year}-12"
    return f"{year}-01-01", f"{year}-12-31"


def _chave_de_janela(spec: OlindaDataset, row: Mapping[str, Any]) -> str:
    """O período da linha como texto comparável: a chave, ou ``AAAA-MM`` no SICOR."""
    chave = spec.key or ""
    if spec.modo == MODO_ANO_MES:
        return f"{row.get(chave, '')}-{row.get(spec.month_key or '', '')}"
    return str(row.get(chave, ""))


def _last_key(spec: OlindaDataset, rows: Sequence[Mapping[str, Any]]) -> str | None:
    if not spec.key:
        return None
    chaves = [_chave_de_janela(spec, r) for r in rows if r.get(spec.key) is not None]
    return max(chaves) if chaves else None


def is_frozen(
    spec: OlindaDataset, year: int | None, path: Path, today: dt.date
) -> str | None:
    """Motivo de a entrada dispensar consulta (``None`` se precisa consultar).

    - ``"frozen"``: o ano fechou e o arquivo foi verificado depois da janela de
      rebaixa que o sucede, então nada mais muda nele.
    - ``"verified-today"``: o arquivo já foi verificado hoje (segunda execução do
      dia, ou retomada depois de uma interrupção).

    Sem arquivo, sem sidecar ou sem a data de verificação a resposta é ``None``.
    Dimensão (sem chave de data) sempre consulta, exceto na verificação do dia.
    """
    if not path.exists():
        return None
    manifest = read_manifest_sidecar(path)
    verified = (manifest.metadata or {}).get("verified_on") if manifest else None
    if not isinstance(verified, str):
        return None
    try:
        verified_on = dt.date.fromisoformat(verified)
    except ValueError:
        return None
    if verified_on == today:
        return "verified-today"
    if spec.key is None or year is None:
        return None
    prazo = spec.freeze_days if spec.freeze_days is not None else spec.window_days
    closing = dt.date(year, 12, 31) + dt.timedelta(days=prazo or 0)
    return "frozen" if verified_on > closing else None


def _window_start(
    spec: OlindaDataset,
    year: int,
    existing: Sequence[Mapping[str, Any]],
    *,
    force: bool,
) -> str:
    """Primeira chave a pedir: o início do ano, ou a janela de rebaixa."""
    if spec.modo == MODO_FUNCAO:
        return str(year)  # o ano inteiro: a função não deixa pedir menos
    if spec.modo == MODO_ANO_MES:
        return _window_start_ano_mes(spec, year, existing, force=force)
    first, _ = _year_bounds(spec, year)
    last = _last_key(spec, existing)
    if force or spec.window_days is None or last is None:
        return first
    if spec.monthly_key:
        return first
    from_day = dt.date.fromisoformat(last[:10]) - dt.timedelta(days=spec.window_days)
    return max(first, from_day.isoformat())


def _window_start_ano_mes(
    spec: OlindaDataset,
    year: int,
    existing: Sequence[Mapping[str, Any]],
    *,
    force: bool,
) -> str:
    """``AAAA-MM`` do primeiro mês a pedir (janeiro, ou a janela antes do último)."""
    first = f"{year}-01"
    last = _last_key(spec, existing)
    if force or spec.window_days is None or last is None:
        return first
    from_day = dt.date(int(last[:4]), int(last[5:7]), 1) - dt.timedelta(
        days=spec.window_days
    )
    return max(first, f"{from_day.year}-{from_day.month:02d}")


def _fetch_dimension(
    fetch: PageFetcher, page_size: int
) -> tuple[list[dict[str, Any]], int]:
    top = max(page_size, 100_000)
    rows = [dict(r) for r in fetch({"$top": str(top)})]
    if len(rows) >= top:
        raise FetchError(
            f"dimensão com {len(rows)} linhas, o limite de uma consulta: "
            "resposta possivelmente truncada"
        )
    return rows, 1


def _fetch_year(
    fetch: PageFetcher,
    spec: OlindaDataset,
    year: int,
    start: str,
    page_size: int,
) -> tuple[list[dict[str, Any]], int]:
    assert spec.key is not None
    _, stop = _year_bounds(spec, year)
    rows: list[dict[str, Any]] = []
    pages = 0
    for page in iter_odata_key_pages(
        fetch,
        key=spec.key,
        page_size=page_size,
        start=start,
        stop=stop,
        unique_key=False,
        tiebreak=spec.order,
    ):
        pages += 1
        rows.extend(dict(r) for r in page)
    return rows, pages


def _ano_da_linha(spec: OlindaDataset, row: Mapping[str, Any]) -> int:
    valor = row.get(spec.key) if spec.key else None
    try:
        return int(str(valor)[:4])
    except (TypeError, ValueError):
        raise FetchError(
            f"{spec.dataset}: linha sem ano legível em {spec.key!r} ({valor!r})"
        ) from None


def _fetch_funcao(
    fetch: PageFetcher, spec: OlindaDataset, year: int
) -> tuple[list[dict[str, Any]], int]:
    """O ano de uma função de meios de pagamento, pelo piso ``param_start``.

    A fonte devolve do piso em diante, até ``$top`` linhas, e a ordem varia por
    função (a maioria cresce no período; as séries mensal e trimestral dos meios
    decrescem; a de cartões vem misturada): ficam as linhas do ano e cai o resto.
    Resposta que não chega ao limite é completa, em qualquer ordem. A que chega ao
    limite só é completa se cresce no período e alcançou um ano posterior; senão o
    corte pode ter levado linhas do ano, e é erro. Linha anterior ao piso também é erro.
    """
    assert spec.param and spec.param_start
    top = OLINDA_CONSULTA_MAXIMA
    rows = [
        dict(r)
        for r in fetch(
            {
                f"@{spec.param}": f"'{spec.param_start.format(year=year)}'",
                "$top": str(top),
            }
        )
    ]
    anos = [_ano_da_linha(spec, r) for r in rows]
    if anos and min(anos) < year:
        raise FetchError(
            f"{spec.dataset} {year}: a fonte devolveu {min(anos)}, antes do piso pedido"
        )
    if len(rows) >= top and (anos != sorted(anos) or anos[-1] <= year):
        raise FetchError(
            f"{spec.dataset} {year}: {len(rows)} linhas, o limite de uma consulta, "
            "sem passar do ano: resposta possivelmente truncada"
        )
    return [r for r, a in zip(rows, anos, strict=True) if a == year], 1


def _fetch_ano_mes(
    fetch: PageFetcher,
    spec: OlindaDataset,
    year: int,
    start: str,
    today: dt.date,
) -> tuple[list[dict[str, Any]], int]:
    """Os meses do ano de ``start`` (``AAAA-MM``) em diante, um pedido por mês.

    No ano corrente para no mês de hoje; os meses ainda não publicados voltam vazios.
    """
    assert spec.key and spec.month_key
    ultimo = today.month if year == today.year else 12
    rows: list[dict[str, Any]] = []
    pedidos = 0
    for mes in range(int(start[5:7]), ultimo + 1):
        pedidos += 1
        page = [
            dict(r)
            for r in fetch(
                {
                    "$filter": (
                        f"{spec.key} eq '{year}' and {spec.month_key} eq '{mes:02d}'"
                    ),
                    "$top": str(OLINDA_CONSULTA_MAXIMA),
                }
            )
        ]
        if len(page) >= OLINDA_CONSULTA_MAXIMA:
            raise FetchError(
                f"{spec.dataset} {year}-{mes:02d}: {len(page)} linhas, o limite de "
                "uma consulta: resposta possivelmente truncada"
            )
        rows.extend(page)
    return rows, pedidos


def _guard_shrink(
    spec: OlindaDataset,
    year: int | None,
    start: str | None,
    existing: Sequence[Mapping[str, Any]],
    fetched: Sequence[Mapping[str, Any]],
    *,
    force: bool,
) -> None:
    """Recusa a resposta vazia ou muito menor do que o que já havia na janela."""
    if spec.key and start is not None:
        antes = [r for r in existing if _chave_de_janela(spec, r) >= start]
    else:
        antes = list(existing)
    if not antes:
        return
    if not fetched:
        raise FetchError(
            f"{spec.dataset} {year or ''}: a fonte devolveu zero linhas para uma "
            f"janela que tinha {len(antes)}; o arquivo foi mantido"
        )
    if (
        not force
        and len(antes) >= _ENCOLHIMENTO_AMOSTRA
        and len(fetched) < _ENCOLHIMENTO_MINIMO * len(antes)
    ):
        raise FetchError(
            f"{spec.dataset} {year or ''}: a fonte devolveu {len(fetched)} linhas "
            f"para uma janela que tinha {len(antes)}; o arquivo foi mantido "
            "(use --force se a redução é real)"
        )


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _write_manifest(
    path: Path,
    spec: OlindaDataset,
    *,
    url: str,
    source_id: str,
    producer: str,
    rows: Sequence[Mapping[str, Any]],
    today: dt.date,
    window_start: str | None,
    content_sha256: str,
    extra: Mapping[str, Any] | None = None,
) -> None:
    manifest = DownloadManifest.from_file(
        source_id=source_id,
        dataset_id=spec.group,
        url=url,
        file_path=path,
        path=path.name,
        producer=producer,
        metadata={
            "entity_set": spec.entity_set,
            "rows": len(rows),
            "last_key": _last_key(spec, rows),
            "window_start": window_start,
            "window_days": spec.window_days,
            "verified_on": today.isoformat(),
            **(extra or {}),
        },
    )
    manifest = replace(
        manifest,
        source_meta=SourceMetadata(
            content_type="application/json",
            content_length=manifest.size_bytes,
            requested_url=url,
            modified_source="coleta",
        ),
        content_sha256=content_sha256,
        normalizer=NORMALIZER,
    )
    write_manifest_sidecar(path, manifest)


class _Recorder:
    """Embrulha o ``fetch_page`` para guardar a URL da primeira página."""

    def __init__(self, fetch: PageFetcher) -> None:
        self.fetch = fetch
        self.first: dict[str, str] | None = None

    def __call__(self, params: Mapping[str, str]) -> Sequence[Mapping[str, Any]]:
        if self.first is None:
            self.first = dict(params)
        return self.fetch(params)


def _posicao_das_linhas(
    spec: OlindaDataset, rows: Sequence[Mapping[str, Any]], today: dt.date
) -> dt.date:
    """A data da posição da resposta (``DD/MM/AAAA``, a mesma em todas as linhas).

    Raises:
        FetchError: Posição ausente, ilegível, diferente entre linhas ou posterior a
            hoje: a data nomeia o arquivo, então não se adivinha.
    """
    campo = spec.posicao or ""
    valores = {str(r.get(campo)) for r in rows}
    if len(valores) != 1:
        raise FetchError(
            f"{spec.dataset}: a resposta traz {len(valores)} valores de {campo!r} "
            f"({sorted(valores)[:3]}), esperava um: retrato de uma posição só"
        )
    (valor,) = valores
    try:
        posicao = dt.datetime.strptime(valor, "%d/%m/%Y").date()
    except ValueError:
        raise FetchError(
            f"{spec.dataset}: {campo!r} ilegível ({valor!r}), esperava DD/MM/AAAA"
        ) from None
    if posicao > today:
        raise FetchError(
            f"{spec.dataset}: posição {posicao.isoformat()} posterior a hoje "
            f"({today.isoformat()}); nada foi gravado"
        )
    return posicao


def _sync_retrato(
    fetch: PageFetcher,
    spec: OlindaDataset,
    pasta: Path,
    *,
    today: dt.date,
    force: bool,
    page_size: int,
    source_id: str,
    producer: str,
    progress: Callable[[int, int], None] | None,
) -> SyncOutcome:
    """Coleta o retrato vigente e o grava no arquivo da data da posição dele.

    Uma consulta só. O arquivo é ``<dataset>_<AAAA-MM-DD>@<hoje>.json`` com a data
    da posição lida da resposta. Os retratos anteriores ficam como estão. A resposta
    é comparada com a posição mais recente já guardada (recusa vazio ou menos de 80%
    das linhas, como nas dimensões); a mesma posição com o mesmo conteúdo só registra
    a verificação do dia no sidecar da versão vigente.
    """
    ultimo = latest_retrato(pasta, spec)
    if not force and ultimo is not None:
        if is_frozen(spec, None, ultimo, today) == "verified-today":
            return SyncOutcome("verified-today", ultimo)
    if progress is not None:
        progress(0, 0)
    try:
        anterior = read_rows(ultimo) if ultimo is not None else []
    except (OSError, ValueError, FetchError) as exc:
        logger.warning("%s ilegível (%s); retrato anterior desconsiderado", ultimo, exc)
        anterior, force = [], True
    recorder = _Recorder(fetch)
    fetched, pages = _fetch_dimension(recorder, page_size)
    _guard_shrink(spec, None, None, anterior, fetched, force=force)
    if not fetched:
        return SyncOutcome("empty", pasta / retrato_filename(spec, today, today))
    posicao = _posicao_das_linhas(spec, fetched, today)
    novo = pasta / retrato_filename(spec, posicao, today)
    recente = data_do_retrato(spec, ultimo) if ultimo is not None else None
    if recente is not None and posicao < recente:
        logger.warning(
            "%s: a fonte voltou à posição %s, anterior à mais recente guardada (%s)",
            spec.dataset,
            posicao.isoformat(),
            recente.isoformat(),
        )
    vigente = latest_version(novo)  # a mesma posição, outro carimbo
    data = serialize_rows(spec, fetched)
    digest = hashlib.sha256(data).hexdigest()
    unchanged = (
        vigente is not None
        and hashlib.sha256(vigente.read_bytes()).hexdigest() == digest
    )
    if unchanged:
        assert vigente is not None
        novo = vigente
    else:
        _write_atomic(novo, data)
        if progress is not None:
            progress(len(data), len(data))
    url = olinda_url(spec.url, {"$format": "json", **(recorder.first or {})})
    _write_manifest(
        novo,
        spec,
        url=url,
        source_id=source_id,
        producer=producer,
        rows=fetched,
        today=today,
        window_start=None,
        content_sha256=digest,
        extra={"posicao": posicao.isoformat()},
    )
    status: SyncStatus = (
        "unchanged" if unchanged else ("updated" if vigente is not None else "created")
    )
    logger.info(
        "%s %s: %s (%d linhas, posição %s)",
        spec.dataset,
        novo.name,
        status,
        len(fetched),
        posicao.isoformat(),
    )
    return SyncOutcome(
        status, novo, rows=len(fetched), fetched=len(fetched), pages=pages
    )


def sync_olinda_entry(
    fetch: PageFetcher,
    spec: OlindaDataset,
    year: int | None,
    path: Path,
    *,
    previous: Path | None = None,
    today: dt.date | None = None,
    force: bool = False,
    page_size: int = OLINDA_PAGE_SIZE,
    source_id: str = "bcb-microdados",
    producer: str = "bcb-microdados",
    progress: Callable[[int, int], None] | None = None,
) -> SyncOutcome:
    """Coleta uma entrada (um ano de um conjunto, ou uma dimensão) e grava ``path``.

    Args:
        fetch: ``fetch_page(params)`` do conjunto (``olinda_page_fetcher``).
        spec: O conjunto.
        year: O ano da chave; ``None`` para dimensão.
        path: O JSON de destino: o nome com o carimbo de hoje. No retrato
            (``MODO_RETRATO``) só vale a pasta: o arquivo gravado leva a data da
            posição lida da resposta (``retrato_filename``) e vem em
            ``SyncOutcome.path``; ``previous`` é ignorado (a base é o retrato da
            posição mais recente).
        previous: A versão vigente de que a coleta parte (``latest_version``). Sem
            ela, ``path`` é a versão vigente se existir. Com conteúdo igual, a
            vigente é mantida e ``path`` não é gravado; com conteúdo novo, ``path``
            é gravado e a vigente fica como está (a não ser que seja o próprio
            ``path``, que então é reescrito).
        today: Hoje (injetável nos testes).
        force: Rebaixa o ano inteiro e ignora a verificação do dia e o
            congelamento do ano fechado.
        page_size: ``$top`` de cada página.
        source_id: Fonte do manifesto.
        producer: Produtor do manifesto.
        progress: Callback ``(baixado, total)`` do host: ``(0, 0)`` ao abrir a
            consulta e ``(n, n)`` com o tamanho do arquivo gravado, para o resumo do
            ``sync`` contar a entrada como transferida e somar os bytes.

    Raises:
        FetchError: A fonte devolveu vazio ou muito menos linhas do que já havia
            na janela, ou um JSON fora do formato; o arquivo anterior fica como está.
        ODataPaginationError: A fonte ignorou o filtro de chave.
    """
    today = today or dt.date.today()
    if spec.modo == MODO_RETRATO:
        return _sync_retrato(
            fetch,
            spec,
            path.parent,
            today=today,
            force=force,
            page_size=page_size,
            source_id=source_id,
            producer=producer,
            progress=progress,
        )
    if previous is None and path.exists():
        previous = path
    vigente = previous if previous is not None and previous.exists() else None
    if not force and vigente is not None:
        motivo = is_frozen(spec, year, vigente, today)
        if motivo == "frozen":
            return SyncOutcome("frozen", vigente)
        if motivo == "verified-today":
            return SyncOutcome("verified-today", vigente)

    if progress is not None:
        progress(0, 0)
    try:
        existing = read_rows(vigente) if vigente is not None else []
    except (OSError, ValueError, FetchError) as exc:
        # Arquivo truncado ou de outro formato: não trava a entrada para sempre,
        # recoleta o ano inteiro e troca o arquivo.
        logger.warning("%s ilegível (%s); recoletando do começo", vigente, exc)
        existing, force = [], True
    recorder = _Recorder(fetch)
    if spec.key is None:
        start: str | None = None
        fetched, pages = _fetch_dimension(recorder, page_size)
        kept: list[dict[str, Any]] = []
    else:
        if year is None:
            raise ValueError(f"{spec.dataset}: entrada com chave de data exige o ano")
        start = _window_start(spec, year, existing, force=force)
        if spec.modo == MODO_FUNCAO:
            fetched, pages = _fetch_funcao(recorder, spec, year)
        elif spec.modo == MODO_ANO_MES:
            fetched, pages = _fetch_ano_mes(recorder, spec, year, start, today)
        else:
            fetched, pages = _fetch_year(recorder, spec, year, start, page_size)
        kept = [r for r in existing if _chave_de_janela(spec, r) < start]

    _guard_shrink(spec, year, start, existing, fetched, force=force)
    merged = [*kept, *fetched]
    if not merged:
        return SyncOutcome("empty", path, window_start=start, pages=pages)

    data = serialize_rows(spec, merged)
    digest = hashlib.sha256(data).hexdigest()
    first_params = recorder.first or {}
    url = olinda_url(spec.url, {"$format": "json", **first_params})
    unchanged = (
        vigente is not None
        and hashlib.sha256(vigente.read_bytes()).hexdigest() == digest
    )
    if unchanged:
        assert vigente is not None
        path = vigente
    else:
        _write_atomic(path, data)
        if progress is not None:
            progress(len(data), len(data))
    _write_manifest(
        path,
        spec,
        url=url,
        source_id=source_id,
        producer=producer,
        rows=merged,
        today=today,
        window_start=start,
        content_sha256=digest,
    )
    status: SyncStatus = (
        "unchanged" if unchanged else ("updated" if existing else "created")
    )
    logger.info(
        "%s %s: %s (%d linhas no arquivo, %d baixadas em %d página(s))",
        spec.dataset,
        year or "",
        status,
        len(merged),
        len(fetched),
        pages,
    )
    return SyncOutcome(
        status,
        path,
        rows=len(merged),
        fetched=len(fetched),
        window_start=start,
        pages=pages,
    )
