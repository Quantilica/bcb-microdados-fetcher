"""Dataset catalog for bcb-microdados-fetcher.

- **SCR.data** (grupo ``scr``): não há listagem JSON; o catálogo itera os anos com HEAD
  (``/pda/desig/scrdata_{ano}.zip``, o nome do arquivo na origem) e só inclui os que
  existem. Se o HEAD for inconclusivo (rede), mantém o ano (aritmética) e conta o erro.
- **ESTBAN** e **COSIF**: os caminhos antigos (``/estban/...``, ``/cosif/...``) viraram
  a SPA do BCB (HTML), mas a listagem JSON interna segue respondendo
  (``conteudosite`` -> ``Documentos/byListGuid``). O catálogo usa sempre a ``Url`` da
  listagem, nunca monta o nome do arquivo. A ESTBAN publica duas séries, por município
  e por agência: cada uma é um grupo (``estban-municipio`` e ``estban-agencia``), com
  pasta própria no bruto; ``estban`` é apelido de grupo que reúne as duas.
- **Focus (``expectativas-*``) e taxas de juros (``juros-*``)**: conjuntos de entidades
  OData do Olinda. Cada conjunto é um grupo, com o nome do dataset do lake e da pasta
  do bruto (``expectativas-selic``); ``expectativas`` e ``juros`` são apelidos de grupo
  que reúnem os conjuntos de cada serviço. O catálogo é estático (um conjunto e um ano
  por entrada, do primeiro ano com dados até o corrente) e a descoberta só confere o
  documento do serviço (os conjuntos esperados existem, e os novos são avisados).
- **Agências, meios de pagamento e SICOR**: também conjuntos do Olinda, no mesmo
  catálogo estático. ``agencias`` é o retrato diário (uma consulta, uma entrada; o
  fetcher acumula um arquivo do bruto e uma partição do lake por data da posição,
  ``constants.MODO_RETRATO``);
  ``pagamentos-*`` (12 funções com parâmetro "a partir de") e ``sicor-*`` (três
  conjuntos municipais, um mês por consulta) têm um arquivo por ano (ver
  ``constants.MODO_*``). ``pagamentos`` e ``sicor`` são apelidos de grupo.
"""

from __future__ import annotations

import datetime as dt
import logging
import os
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from ._catalog_base import DatasetEntry, GroupInfo, annual_datasets
from .client import BcbMicrodadosClient, olinda_url
from .constants import (
    AGENCIAS_DATASETS,
    AGENCIAS_URL,
    BCB_BASE_URL,
    COSIF_IDENTIFICADOR,
    COSIF_SEGMENTOS,
    ESTBAN_DATASETS,
    ESTBAN_IDENTIFICADOR,
    ESTBAN_PASTAS,
    EXPECTATIVAS_DATASETS,
    EXPECTATIVAS_URL,
    JUROS_DATASETS,
    MODO_ANO_MES,
    MODO_FUNCAO,
    OLINDA_CONSULTA_MAXIMA,
    OLINDA_ODATA_DATASETS,
    OLINDA_PAGE_SIZE,
    PAGAMENTOS_DATASETS,
    PAGAMENTOS_URL,
    PIX_DATASET,
    PIX_MUNICIPIO_URL_TEMPLATE,
    PIX_START,
    SCR_DATASET,
    SCR_START_YEAR,
    SCR_SUBREGIAO_DATASET,
    SCR_SUBREGIAO_START,
    SCR_SUBREGIAO_URL_TEMPLATE,
    SCR_URL_TEMPLATE,
    SICOR_DATASETS,
    SICOR_URL,
    TAXA_JUROS_URL,
    OlindaDataset,
)
from .odata_sync import OLINDA_ODATA_PROTOCOL

__all__ = [
    "DatasetEntry",
    "GroupInfo",
    "GROUPS",
    "GROUP_ALIASES",
    "DiscoveryReport",
    "discover",
    "group_failures",
    "list_datasets",
    "parse_documentos",
    "resolve_group",
]

logger = logging.getLogger(__name__)


def _build_scr_entries(
    years: list[int] | None = None, *, end_year: int | None = None
) -> list[DatasetEntry]:
    """Build entries for SCR.data (annual ZIPs), opcionalmente só ``years``."""
    entries = annual_datasets(
        group=SCR_DATASET,
        base_id=SCR_DATASET,
        name_template="SCR.data — Carteira de Crédito ({year})",
        url_template=SCR_URL_TEMPLATE,
        start_year=SCR_START_YEAR,
        end_year=end_year or dt.date.today().year,
        ext="zip",
    )
    if years is not None:
        entries = [e for e in entries if e.year in set(years)]
    return entries


#: grupos mensais servidos por funções OData do Olinda (um JSON por mês).
OLINDA_GROUPS: dict[str, dict[str, Any]] = {
    PIX_DATASET: {
        "name": "Pix — Transações por Município (Olinda Pix_DadosAbertos)",
        "template": PIX_MUNICIPIO_URL_TEMPLATE,
        "start": PIX_START,
    },
    SCR_SUBREGIAO_DATASET: {
        "name": "SCR por Sub-região (Olinda scr_sub_regiao)",
        "template": SCR_SUBREGIAO_URL_TEMPLATE,
        "start": SCR_SUBREGIAO_START,
    },
}


def _build_olinda_entries(
    group: str, *, today: dt.date | None = None
) -> list[DatasetEntry]:
    """Uma entrada por mês, do primeiro mês com dados até o mês corrente."""
    meta = OLINDA_GROUPS[group]
    today = today or dt.date.today()
    year, month = meta["start"]
    entries: list[DatasetEntry] = []
    while (year, month) <= (today.year, today.month):
        entries.append(
            DatasetEntry(
                id=f"{group}_{year}-{month:02d}",
                base_id=group,
                name=f"{meta['name']} ({year}-{month:02d})",
                url=meta["template"].format(ym=f"{year}{month:02d}"),
                ext="json",
                group=group,
                year=year,
                month=month,
                extra={"stable_name": True, "protocol": "olinda-function"},
            )
        )
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return entries


#: serviços OData do Olinda que publicam os conjuntos de entidades. Cada conjunto é um
#: grupo do catálogo (``OLINDA_ODATA_DATASETS``); o serviço só serve à conferência do
#: documento na descoberta e ao apelido de grupo que reúne os seus conjuntos.
ODATA_SERVICES: dict[str, dict[str, Any]] = {
    "expectativas": {
        "datasets": EXPECTATIVAS_DATASETS,
        "service_url": EXPECTATIVAS_URL,
    },
    "juros": {
        "datasets": JUROS_DATASETS,
        "service_url": TAXA_JUROS_URL,
        # mesmas linhas de ``ConsultaUnificada``, mas com ``codigoSegmento`` e
        # ``codigoModalidade`` nulos: não é coletado.
        "ignored": frozenset({"TaxasJurosDiariaPorInicioPeriodo"}),
    },
    "agencias": {
        "datasets": AGENCIAS_DATASETS,
        "service_url": AGENCIAS_URL,
    },
    "pagamentos": {
        "datasets": PAGAMENTOS_DATASETS,
        "service_url": PAGAMENTOS_URL,
        # o documento do serviço lista cada função duas vezes: a função (que o
        # catálogo declara) e o conjunto de entidades ``_Função``, que dá 500.
        "ignored": frozenset(f"_{d.entity_set}" for d in PAGAMENTOS_DATASETS),
    },
    "sicor": {
        "datasets": SICOR_DATASETS,
        "service_url": SICOR_URL,
        # os outros 14 conjuntos do SICOR são agregados por UF, região, instituição
        # ou faixa, sem município: fora do escopo (só os três municipais entram).
        "ignored": frozenset(
            {
                "SegmentoTipoPessoa",
                "ComercRegiaoUFProduto",
                "FonteRecursosIF",
                "RegiaoUFGenero",
                "Faixa",
                "FaixaUF",
                "ProgramaSubprogramaRegiaoUF",
                "RegiaoUF",
                "CusteioRegiaoUFProduto",
                "SegmentoIF",
                "InvestRegiaoUFProduto",
                "FonteRecursos",
                "SegmentoIFRegiaoUF",
                "ProgramaSubprograma",
            }
        ),
    },
}
#: grupos de conjuntos de entidades OData (um arquivo por ano da chave de data).
ODATA_GROUPS: tuple[str, ...] = tuple(OLINDA_ODATA_DATASETS)


def _odata_url(spec: OlindaDataset, year: int, page_size: int) -> str:
    """A URL da (primeira) consulta do ano de um conjunto com data."""
    if spec.modo == MODO_FUNCAO:
        assert spec.param and spec.param_start
        return olinda_url(
            spec.url,
            {
                f"@{spec.param}": f"'{spec.param_start.format(year=year)}'",
                "$top": str(OLINDA_CONSULTA_MAXIMA),
                "$format": "json",
            },
        )
    if spec.modo == MODO_ANO_MES:
        return olinda_url(
            spec.url,
            {
                "$filter": f"{spec.key} eq '{year}' and {spec.month_key} eq '01'",
                "$top": str(OLINDA_CONSULTA_MAXIMA),
                "$format": "json",
            },
        )
    first, last = (
        (f"{year}-01", f"{year}-12")
        if spec.monthly_key
        else (f"{year}-01-01", f"{year}-12-31")
    )
    return olinda_url(
        spec.url,
        {
            "$filter": f"{spec.key} ge '{first}' and {spec.key} le '{last}'",
            "$orderby": ",".join([str(spec.key), *spec.order]),
            "$top": str(page_size),
            "$format": "json",
        },
    )


def _odata_entry(
    spec: OlindaDataset, year: int | None, *, page_size: int = OLINDA_PAGE_SIZE
) -> DatasetEntry:
    """A entrada de um ano de um conjunto OData (``year=None``: dimensão)."""
    extra = {
        "protocol": OLINDA_ODATA_PROTOCOL,
        "entity_set": spec.entity_set,
    }
    if spec.key is None or year is None:
        return DatasetEntry(
            id=spec.dataset,
            base_id=spec.dataset,
            name=spec.name,
            url=olinda_url(spec.url, {"$top": "100000", "$format": "json"}),
            ext="json",
            group=spec.group,
            extra=extra,
        )
    return DatasetEntry(
        id=f"{spec.dataset}_{year}",
        base_id=spec.dataset,
        name=f"{spec.name} ({year})",
        url=_odata_url(spec, year, page_size),
        ext="json",
        group=spec.group,
        year=year,
        extra=extra,
    )


def _build_odata_entries(
    group: str, *, today: dt.date | None = None
) -> list[DatasetEntry]:
    """Um arquivo por ano do conjunto (do primeiro ano com dados ao corrente)."""
    today = today or dt.date.today()
    spec = OLINDA_ODATA_DATASETS[group]
    if spec.key is None:
        return [_odata_entry(spec, None)]
    assert spec.start_year is not None
    return [_odata_entry(spec, year) for year in range(spec.start_year, today.year + 1)]


def _build_all_groups() -> dict[str, GroupInfo]:
    """Assemble all dataset groups (ESTBAN/COSIF só existem via descoberta)."""
    return {
        SCR_DATASET: GroupInfo(
            name="SCR.data — Carteira de Crédito Agregada",
            entries=_build_scr_entries(),
        ),
        **{
            group: GroupInfo(name=meta["name"], entries=_build_olinda_entries(group))
            for group, meta in OLINDA_GROUPS.items()
        },
        **{
            meta["dataset"]: GroupInfo(name=meta["name"], entries=[])
            for meta in ESTBAN_PASTAS.values()
        },
        "cosif": GroupInfo(
            name="COSIF — Balancetes e Balanços Patrimoniais", entries=[]
        ),
        **{
            group: GroupInfo(
                name=OLINDA_ODATA_DATASETS[group].name,
                entries=_build_odata_entries(group),
            )
            for group in ODATA_GROUPS
        },
    }


_GROUPS_MAP = _build_all_groups()

GROUPS: dict[str, dict[str, Any]] = {
    grp: info.to_dict() for grp, info in _GROUPS_MAP.items()
}

_FOCUS = [d.dataset for d in EXPECTATIVAS_DATASETS]
_JUROS = [d.dataset for d in JUROS_DATASETS]
_PAGAMENTOS = [d.dataset for d in PAGAMENTOS_DATASETS]
_SICOR = [d.dataset for d in SICOR_DATASETS]

#: apelido de grupo -> grupos canônicos. ``expectativas`` e ``juros`` são os temas dos
#: conjuntos do Focus e das taxas de juros (um grupo por conjunto, ``expectativas-*`` e
#: ``juros-*``); ``estban`` reúne os dois grupos da ESTBAN. Os apelidos seguem a
#: gramática dos ids (minúsculas e hífen).
GROUP_ALIASES: dict[str, list[str]] = {
    "padrao": [SCR_DATASET],
    "credito": [SCR_DATASET],
    "scr-data": [SCR_DATASET],
    "estban": list(ESTBAN_DATASETS),
    "estatistica-bancaria": list(ESTBAN_DATASETS),
    "bancos": ["cosif"],
    "balancetes": ["cosif"],
    "balancos": ["cosif"],
    "pix": [PIX_DATASET],
    "pix-municipio": [PIX_DATASET],
    "scr-risco": [SCR_SUBREGIAO_DATASET],
    "expectativas": _FOCUS,
    "focus": _FOCUS,
    "expectativas-focus": _FOCUS,
    "juros": _JUROS,
    "taxas-juros": _JUROS,
    "taxa-juros": _JUROS,
    "pagamentos": _PAGAMENTOS,
    "meios-pagamento": _PAGAMENTOS,
    "sicor": _SICOR,
    "credito-rural": _SICOR,
}


def resolve_group(group: str) -> list[str]:
    """Os grupos canônicos de um nome de grupo ou apelido (``[]`` se desconhecido)."""
    return list(GROUP_ALIASES.get(group) or ([group] if group in GROUPS else []))


# --------------------------------------------------------------------------- #
# Descoberta
# --------------------------------------------------------------------------- #

_PERIODO_NOME = re.compile(r"^(\d{4})(\d{2})")


@dataclass
class DiscoveryReport:
    """Resultado da descoberta: entradas por grupo e erros contados."""

    entries: dict[str, list[DatasetEntry]] = field(default_factory=dict)
    #: (grupo/pasta) cuja listagem falhou ou veio malformada.
    listing_errors: list[str] = field(default_factory=list)
    #: falhas de listagem com a causa: ``(grupo, item, causa)``. Cada uma também
    #: está em ``listing_errors`` (só o item). É o que o ``sync`` reporta.
    failures: list[tuple[str, str, str]] = field(default_factory=list)
    #: ``grupo/pasta`` cuja listagem respondeu bem, mas sem nenhum arquivo: a fonte
    #: não tem arquivo ali (aviso, não falha).
    empty_folders: list[str] = field(default_factory=list)
    #: itens da listagem sem período identificável (nome e data ausentes).
    unparsed: list[str] = field(default_factory=list)
    #: (base_id, ano, mes) com mais de um arquivo; escolhido o canônico.
    duplicates: list[tuple[str, int, int]] = field(default_factory=list)
    #: anos de SCR em que o HEAD foi inconclusivo (mantidos por aritmética).
    scr_inconclusive: list[int] = field(default_factory=list)
    #: meses Olinda (pix, scr-sub-regiao) sem resposta conclusiva (mantidos).
    olinda_inconclusive: list[str] = field(default_factory=list)
    #: conjuntos de entidades que o serviço publica e o catálogo não declara
    #: (``serviço/conjunto``): aviso, nada a baixar até alguém decidir.
    odata_novos: list[str] = field(default_factory=list)
    #: serviços OData cujo documento não respondeu (a conferência não foi feita).
    odata_inconclusive: list[str] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return len(self.listing_errors) + len(self.unparsed)

    def fail(self, group: str, item: str, cause: str) -> None:
        """Registra uma falha de listagem do ``group`` (``item`` e a ``cause``)."""
        self.listing_errors.append(item)
        self.failures.append((group, item, cause))

    def group_failures(self, group: str) -> list[str]:
        """Falhas de listagem do ``group``, cada uma como ``item: causa``."""
        return [f"{item}: {cause}" for g, item, cause in self.failures if g == group]


def _periodo(item: dict[str, Any]) -> tuple[int, int] | None:
    m = _PERIODO_NOME.match(str(item.get("Nome") or ""))
    if m and 1 <= int(m.group(2)) <= 12:
        return int(m.group(1)), int(m.group(2))
    raw = str(item.get("DataDocumento") or "")[:7]
    m2 = re.match(r"^(\d{4})-(\d{2})$", raw)
    if m2:
        return int(m2.group(1)), int(m2.group(2))
    return None


def _ext(nome: str) -> str:
    return "csv" if nome.lower().endswith(".csv") else "zip"


def _is_canonical(nome: str) -> bool:
    # 2025-12 tem ``X.csv.zip`` e ``X.zip.csv.zip``: o segundo é artefato.
    return ".zip.csv" not in nome.lower()


def parse_documentos(
    items: list[dict[str, Any]],
    *,
    group: str,
    base_id: str,
    name_prefix: str,
    extra: dict[str, Any],
    report: DiscoveryReport,
) -> list[DatasetEntry]:
    """Converte a listagem JSON em entradas, deduplicando por período."""
    by_period: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for item in items:
        url = item.get("Url")
        if not url or not item.get("Nome"):
            continue  # pastas/linhas sem arquivo
        per = _periodo(item)
        if per is None:
            report.unparsed.append(f"{base_id}:{item.get('Nome')}")
            continue
        by_period.setdefault(per, []).append(item)

    entries: list[DatasetEntry] = []
    for (year, month), cands in sorted(by_period.items()):
        # mais recente primeiro; depois (estável) os canônicos na frente
        cands.sort(key=lambda i: str(i.get("DataPublicacao") or ""), reverse=True)
        cands.sort(key=lambda i: not _is_canonical(str(i["Nome"])))
        chosen, others = cands[0], cands[1:]
        if others:
            report.duplicates.append((base_id, year, month))
        nome = str(chosen["Nome"])
        url = str(chosen["Url"])
        entries.append(
            DatasetEntry(
                id=f"{base_id}_{year}-{month:02d}",
                base_id=base_id,
                name=f"{name_prefix} ({year}-{month:02d})",
                url=url if url.startswith("http") else f"{BCB_BASE_URL}{url}",
                ext=_ext(nome),
                group=group,
                year=year,
                month=month,
                extra={
                    **extra,
                    "arquivo": nome,
                    "tamanho": int(chosen.get("Tamanho") or 0),
                    "data_publicacao": chosen.get("DataPublicacao"),
                    "duplicatas": [str(o["Nome"]) for o in others],
                },
            )
        )
    return entries


def _describe(exc: BaseException) -> str:
    """Causa legível: ``KeyError('tronco')`` vira ``KeyError: 'tronco'``."""
    text = str(exc)
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def _discover_listing(
    api: BcbMicrodadosClient,
    groups: Sequence[str],
    identificador: str,
    report: DiscoveryReport,
) -> tuple[str, str] | None:
    """Localiza a listagem de ``identificador``; a falha vale a todos os ``groups``."""
    try:
        meta = api.get_conteudo_site(identificador)
        tronco, guid = meta["tronco"], meta["guidLista"]
    except Exception as exc:
        cause = _describe(exc)
        logger.warning("BCB: conteudosite(%s) falhou: %s", identificador, cause)
        for group in groups:
            report.fail(group, f"conteudosite:{identificador}", cause)
        return None
    return tronco, guid


def _check_odata_services(api: BcbMicrodadosClient, report: DiscoveryReport) -> None:
    """Confere o documento de cada serviço OData contra os conjuntos declarados.

    Um conjunto declarado que o serviço não lista é falha do grupo do conjunto (o
    catálogo envelheceu); um que o serviço lista e o catálogo não declara vai a
    ``odata_novos``. Documento que não responde só marca ``odata_inconclusive``: o
    catálogo é estático e o ``sync`` não depende dele.
    """
    for servico, meta in ODATA_SERVICES.items():
        try:
            published = api.list_entity_sets(meta["service_url"])
        except Exception as exc:
            logger.warning("BCB: documento do serviço %s falhou: %s", servico, exc)
            report.odata_inconclusive.append(servico)
            continue
        declared = {d.entity_set: d.dataset for d in meta["datasets"]}
        ignored = meta.get("ignored", frozenset())
        for missing in sorted(set(declared) - published):
            logger.warning(
                "BCB: %s não lista mais o conjunto %s, declarado", servico, missing
            )
            report.fail(
                declared[missing],
                f"{servico}/{missing}",
                "conjunto de entidades ausente do documento do serviço",
            )
        for novo in sorted(published - set(declared) - ignored):
            logger.warning(
                "BCB: %s publica o conjunto %s, não declarado", servico, novo
            )
            report.odata_novos.append(f"{servico}/{novo}")


def discover(
    client: BcbMicrodadosClient | None = None,
    *,
    scr: bool = True,
    odata_services: bool = False,
) -> DiscoveryReport:
    """Monta o catálogo a partir da listagem real do BCB (ESTBAN, COSIF e SCR).

    Com ``odata_services``, confere também o documento dos serviços do Focus e das
    taxas de juros (``refresh_discovery`` liga). Os catálogos desses dois grupos são
    estáticos e entram sempre.
    """
    api = client or BcbMicrodadosClient()
    report = DiscoveryReport(
        entries={
            SCR_DATASET: [],
            **{g: [] for g in ESTBAN_DATASETS},
            "cosif": [],
            **{g: [] for g in OLINDA_GROUPS},
            **{g: _build_odata_entries(g) for g in ODATA_GROUPS},
        }
    )
    if odata_services:
        _check_odata_services(api, report)

    # (identificador da listagem, [(grupo, pasta da listagem, base_id, nome, extra)]):
    # uma listagem pode alimentar mais de um grupo (a ESTBAN, dois).
    plans: list[tuple[str, list[tuple[str, str, str, str, dict[str, Any]]]]] = [
        (
            ESTBAN_IDENTIFICADOR,
            [
                (
                    meta["dataset"],
                    meta["pasta"],
                    meta["dataset"],
                    meta["name"],
                    {"pasta": meta["pasta"], "tipo": slug},
                )
                for slug, meta in ESTBAN_PASTAS.items()
            ],
        ),
        (
            COSIF_IDENTIFICADOR,
            [
                (
                    "cosif",
                    meta["pasta"],
                    f"cosif_{slug}",
                    f"COSIF — {meta['name']}",
                    {
                        "pasta": meta["pasta"],
                        "segmento": slug,
                        "sufixo": meta["sufixo"],
                    },
                )
                for slug, meta in COSIF_SEGMENTOS.items()
            ],
        ),
    ]
    for ident, pastas in plans:
        groups = list(dict.fromkeys(p[0] for p in pastas))
        loc = _discover_listing(api, groups, ident, report)
        if loc is None:
            continue
        tronco, guid = loc
        for group, pasta, base_id, name, extra in pastas:
            try:
                items = api.list_documentos(tronco=tronco, guid_lista=guid, pasta=pasta)
            except Exception as exc:
                cause = _describe(exc)
                logger.warning("BCB: listagem %s/%s falhou: %s", group, pasta, cause)
                report.fail(group, f"{group}/{pasta}", cause)
                continue
            if not items:
                # Resposta válida sem item algum: a fonte não tem arquivo nesta
                # pasta. Não é falha (só se o grupo todo ficar sem arquivo).
                logger.warning("BCB: listagem %s/%s vazia", group, pasta)
                report.empty_folders.append(f"{group}/{pasta}")
                continue
            unparsed_before = len(report.unparsed)
            parsed = parse_documentos(
                items,
                group=group,
                base_id=base_id,
                name_prefix=name,
                extra=extra,
                report=report,
            )
            novos = len(report.unparsed) - unparsed_before
            if novos:
                logger.warning(
                    "BCB: listagem %s/%s: %d item(ns) sem período identificável",
                    group,
                    pasta,
                    novos,
                )
            if not parsed and novos:
                # Há arquivos, mas nenhum com nome/data que o parser entenda:
                # o formato da listagem mudou.
                report.fail(
                    group,
                    f"{group}/{pasta}",
                    f"{novos} item(ns) sem período identificável no nome nem na "
                    "data (formato da listagem mudou?)",
                )
                continue
            report.entries[group].extend(parsed)
        for group in groups:
            if not report.entries[group] and not report.group_failures(group):
                # Todas as pastas responderam, nenhuma com arquivo: o grupo ficaria
                # vazio sem erro nenhum. O BCB mantém a série há anos; tratar como
                # catálogo que quebrou, não como "nada a baixar".
                n = sum(1 for p in pastas if p[0] == group)
                report.fail(
                    group,
                    group,
                    f"a listagem respondeu, mas nenhuma das {n} pasta(s) tem arquivo",
                )

    if scr:
        # Sem listagem JSON para o SCR.data: HEAD ano a ano (inclui o ano seguinte,
        # que passa a existir quando o BCB publica o primeiro mês).
        years: list[int] = []
        for e in _build_scr_entries(end_year=dt.date.today().year + 1):
            ok = api.url_exists(e.url)
            if ok is None:
                report.scr_inconclusive.append(e.year or 0)
            if ok is not False:
                years.append(e.year or 0)
        report.entries[SCR_DATASET] = _build_scr_entries(
            years, end_year=dt.date.today().year + 1
        )
    for group in OLINDA_GROUPS:
        report.entries[group] = _prune_unpublished(
            api, _build_olinda_entries(group), report
        )
    return report


def _prune_unpublished(
    api: BcbMicrodadosClient, entries: list[DatasetEntry], report: DiscoveryReport
) -> list[DatasetEntry]:
    """Tira do fim os meses que o Olinda ainda devolve vazios (não publicados).

    Olha no máximo 4 meses do fim; resposta inconclusiva mantém o mês (e o conta).
    """
    kept = list(entries)
    for _ in range(4):
        if not kept:
            break
        ok = api.has_rows(kept[-1].url)
        if ok is True:
            break
        if ok is None:
            report.olinda_inconclusive.append(kept[-1].id)
            break
        kept.pop()
    return kept


_REPORT: DiscoveryReport | None = None


def refresh_discovery(client: BcbMicrodadosClient | None = None) -> DiscoveryReport:
    """Executa a descoberta e passa a servir ``list_datasets`` com ela."""
    global _REPORT
    _REPORT = discover(client, odata_services=True)
    return _REPORT


def last_discovery() -> DiscoveryReport | None:
    return _REPORT


def _discovery_enabled() -> bool:
    return os.environ.get("BCB_DISCOVER", "1") not in ("0", "false", "no")


#: grupos sem catálogo estático: só a descoberta os produz.
_GRUPOS_SO_POR_DESCOBERTA = (*ESTBAN_DATASETS, "cosif")


def group_failures(group: str) -> list[str]:
    """Falhas de descoberta do ``group`` (nome canônico ou apelido), ``item: causa``.

    Vazio quando a descoberta deu certo para o grupo (inclusive quando a fonte
    não tem arquivo numa pasta). ESTBAN e COSIF só existem por descoberta: com ela
    desligada (``BCB_DISCOVER=0``) o grupo pedido não tem catálogo, e isso é
    falha, não "nada a baixar".
    """
    falhas: list[str] = []
    for canon in resolve_group(group):
        if _REPORT is not None:
            falhas.extend(_REPORT.group_failures(canon))
        elif canon in _GRUPOS_SO_POR_DESCOBERTA and not _discovery_enabled():
            falhas.append(
                f"{canon}: descoberta desligada (BCB_DISCOVER), "
                "o grupo não tem catálogo estático"
            )
    return falhas


def _group_entries(group: str) -> list[dict[str, Any]]:
    if _REPORT is not None and (
        group == SCR_DATASET
        or group in OLINDA_GROUPS
        or group in ODATA_GROUPS
        or _REPORT.entries.get(group)
    ):
        return [e.to_dict() for e in _REPORT.entries.get(group, [])]
    if _REPORT is None and group in _GRUPOS_SO_POR_DESCOBERTA:
        # o ``list`` não passa pelo gancho do host: sem isto sairia vazio e mudo.
        logger.warning(
            "BCB: %s sem catálogo: descoberta desligada (BCB_DISCOVER)", group
        )
    return list(GROUPS[group]["entries"])


def list_datasets(group: str | None = None) -> list[dict[str, Any]]:
    """List datasets for a group or all groups."""
    if _REPORT is None and _discovery_enabled():
        refresh_discovery()
    if group is None:
        entries: list[dict[str, Any]] = []
        for g in GROUPS:
            entries.extend(_group_entries(g))
        return entries

    canons = resolve_group(group)
    if not canons:
        raise ValueError(f"Grupo desconhecido: {group!r}")
    entries = []
    for canon in canons:
        entries.extend(_group_entries(canon))
    return entries
