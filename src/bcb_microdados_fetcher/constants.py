"""Constants and definitions for bcb-microdados-fetcher."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

SOURCE_ID = "bcb-microdados"
BCB_BASE_URL = "https://www.bcb.gov.br"
BCB_CONTEUDO_URL = "https://www.bcb.gov.br/api/servico/sitebcb/conteudosite"
BCB_DOCUMENTOS_URL = "https://www.bcb.gov.br/api/servico/sitebcb/Documentos/byListGuid"
COSIF_IDENTIFICADOR = "cosif"
ESTBAN_IDENTIFICADOR = "estatistica_bancaria_estban"
SCR_URL_TEMPLATE = "https://www.bcb.gov.br/pda/desig/scrdata_{year}.zip"

# COSIF pastas / segmentos
COSIF_SEGMENTOS: dict[str, dict[str, Any]] = {
    "bancos": {
        "pasta": "Bancos",
        "sufixo": "BANCOS",
        "start_year": 1988,
        "end_year": None,
        "name": "Bancos e Caixas Econômicas",
    },
    "cooperativas": {
        "pasta": "Cooperativas-de-credito",
        "sufixo": "COOPERATIVAS",
        "start_year": 1988,
        "end_year": None,
        "name": "Cooperativas de Crédito",
    },
    "consorcios": {
        "pasta": "Administradoras-de-consorcios",
        "sufixo": "CONSORCIOS",
        "start_year": 1988,
        "end_year": None,
        "name": "Administradoras de Consórcios",
    },
    "sociedades": {
        "pasta": "Sociedades",
        "sufixo": "SOCIEDADES",
        "start_year": 1988,
        "end_year": None,
        "name": "Sociedades de Crédito, Financiamento e Investimento",
    },
    "conglomerados": {
        "pasta": "Conglomerados-financeiros",
        "sufixo": "CONGLOMERADOS",
        "start_year": 1988,
        "end_year": 2021,  # Descontinuado em 2021-12
        "name": "Conglomerados Financeiros (Descontinuado)",
    },
    "prudencial": {
        "pasta": "Conglomerados-prudenciais",
        "sufixo": "BLOPRUDENCIAL",
        "start_year": 2014,
        "end_year": None,
        "name": "Conglomerados Prudenciais",
    },
    "combinados": {
        "pasta": "Combinados-cooperativos",
        "sufixo": "COMBINADOS",
        "start_year": 2013,
        "end_year": None,
        "name": "Combinados Cooperativos",
    },
    "liquidacao": {
        "pasta": "Instituicoes-em-regime-especial",
        "sufixo": "LIQUIDACAO",
        "start_year": 1988,
        "end_year": None,
        "name": "Instituições em Regime Especial / Liquidação",
    },
}

# ``pasta`` e ``prefixo`` são os do BCB (listagem e nome do arquivo na origem);
# ``dataset`` é o grupo do catálogo, a pasta do bruto e o dataset do lake.
ESTBAN_PASTAS: dict[str, dict[str, Any]] = {
    "municipio": {
        "dataset": "estban-municipio",
        "pasta": "municipio",
        "prefixo": "ESTBAN",
        "start_year": 1988,
        "name": "Estatística Bancária por Município (Documento 4500)",
    },
    "agencia": {
        "dataset": "estban-agencia",
        "pasta": "agencia",
        "prefixo": "ESTBAN_AG",
        "start_year": 1988,
        "name": "Estatística Bancária por Agência (Documento 4500)",
    },
}

SCR_START_YEAR = 2012

#: datasets do SCR.data (um ZIP por ano) e dos serviços mensais do Olinda; cada um é
#: grupo do catálogo, pasta do bruto e dataset do lake.
SCR_DATASET = "scr"
PIX_DATASET = "pix-municipio-transacoes"
SCR_SUBREGIAO_DATASET = "scr-sub-regiao"
ESTBAN_DATASETS = tuple(meta["dataset"] for meta in ESTBAN_PASTAS.values())

# --- Olinda (OData) -----------------------------------------------------------
# Os dados só respondem pela *função* ``Nome(Param=@Param)?@Param=...``; o
# conjunto de entidades (``_Nome``) devolve 500 (sondado em 2026-11-03).
OLINDA_BASE = "https://olinda.bcb.gov.br/olinda/servico"
PIX_MUNICIPIO_URL_TEMPLATE = (
    OLINDA_BASE
    + "/Pix_DadosAbertos/versao/v1/odata/TransacoesPixPorMunicipio(DataBase=@DataBase)"
    + "?@DataBase=%27{ym}%27&$filter=AnoMes%20eq%20{ym}&$top=10000&$format=json"
)
SCR_SUBREGIAO_URL_TEMPLATE = (
    OLINDA_BASE
    + "/scr_sub_regiao/versao/v1/odata/scr_sub_regiao(DataBase=@DataBase)"
    + "?@DataBase={ym}&$top=100000&$format=json"
)
# Primeiro mês com dados (sondado): Pix 202010 vem vazio e 202011 não; scr_sub_regiao
# responde desde 2006-01 (200501 vem vazio).
PIX_START = (2020, 11)
SCR_SUBREGIAO_START = (2006, 1)


OLINDA_HOST = "olinda.bcb.gov.br"
EXPECTATIVAS_URL = OLINDA_BASE + "/Expectativas/versao/v1/odata"
TAXA_JUROS_URL = OLINDA_BASE + "/taxaJuros/versao/v2/odata"

#: Tamanho da página dos conjuntos de entidades (``$top``): o Olinda aceita 100 mil,
#: mas 20 mil linhas por página mantêm a resposta em poucos segundos.
OLINDA_PAGE_SIZE = 20_000
#: Janela de rebaixa do sync incremental: os últimos 14 dias antes da última data
#: já guardada voltam a ser baixados a cada execução (revisões retroativas).
JANELA_REBAIXA_DIAS = 14


@dataclass(frozen=True)
class OlindaDataset:
    """Um conjunto de entidades OData do Olinda que vira um dataset do lake.

    O ``dataset`` é o nome único do conjunto: grupo do catálogo, pasta do bruto e
    dataset do lake (``expectativas-selic``).

    ``key`` é a coluna de data pela qual se pagina (intervalo de chave, nunca
    ``$skip``) e da qual vem a partição ``ano``; ``None`` marca uma dimensão
    (sem data, baixada inteira numa só consulta, sem partição). ``order`` são as
    colunas que, depois de ``key``, tornam a ordem total (a chave natural da linha).
    ``window_days`` é a janela de rebaixa do ano corrente; ``None`` rebaixa o ano
    inteiro a cada execução (conjuntos pequenos). ``monthly_key`` diz que ``key`` é
    ``AAAA-MM`` (e não ``AAAA-MM-DD``).
    """

    dataset: str
    service_url: str
    entity_set: str
    name: str
    key: str | None = None
    order: tuple[str, ...] = ()
    start_year: int | None = None
    window_days: int | None = JANELA_REBAIXA_DIAS
    monthly_key: bool = False

    @property
    def group(self) -> str:
        """O grupo do catálogo e a pasta do bruto: o próprio ``dataset``."""
        return self.dataset

    @property
    def url(self) -> str:
        """URL do conjunto de entidades."""
        return f"{self.service_url}/{self.entity_set}"


def _focus(
    slug: str,
    entity_set: str,
    name: str,
    start_year: int,
    order: tuple[str, ...],
    key: str = "Data",
) -> OlindaDataset:
    return OlindaDataset(
        dataset=f"expectativas-{slug}",
        service_url=EXPECTATIVAS_URL,
        entity_set=entity_set,
        name=f"Focus — {name}",
        key=key,
        order=order,
        start_year=start_year,
    )


# Os nomes de tipo do ``$metadata`` estão trocados entre conjuntos: os campos de cada
# um vêm das linhas, não do tipo. Anos de início sondados em 2026-12 (primeira
# ``Data`` de cada conjunto). ``baseCalculo`` (0 ou 1) quase duplica as linhas e
# faz parte da chave.
EXPECTATIVAS_DATASETS: tuple[OlindaDataset, ...] = (
    _focus(
        "mensais",
        "ExpectativaMercadoMensais",
        "expectativas mensais",
        2000,
        ("Indicador", "DataReferencia", "baseCalculo"),
    ),
    _focus(
        "anuais",
        "ExpectativasMercadoAnuais",
        "expectativas anuais",
        1999,
        ("Indicador", "IndicadorDetalhe", "DataReferencia", "baseCalculo"),
    ),
    _focus(
        "top5-mensais",
        "ExpectativasMercadoTop5Mensais",
        "Top 5 mensais",
        2001,
        ("Indicador", "DataReferencia", "tipoCalculo"),
    ),
    _focus(
        "top5-anuais",
        "ExpectativasMercadoTop5Anuais",
        "Top 5 anuais",
        2001,
        ("Indicador", "DataReferencia", "tipoCalculo"),
    ),
    _focus(
        "trimestrais",
        "ExpectativasMercadoTrimestrais",
        "expectativas trimestrais",
        2001,
        ("Indicador", "DataReferencia", "baseCalculo"),
    ),
    _focus(
        "top5-selic",
        "ExpectativasMercadoTop5Selic",
        "Top 5 Selic",
        2004,
        ("indicador", "reuniao", "tipoCalculo"),
    ),
    _focus(
        "inflacao-12-meses",
        "ExpectativasMercadoInflacao12Meses",
        "inflação nos próximos 12 meses",
        2001,
        ("Indicador", "Suavizada", "baseCalculo"),
    ),
    _focus(
        "selic",
        "ExpectativasMercadoSelic",
        "Selic por reunião do Copom",
        2004,
        ("Indicador", "Reuniao", "baseCalculo"),
    ),
    _focus(
        "top5-trimestrais",
        "ExpectativaMercadoTop5Trimestral",
        "Top 5 trimestrais",
        2021,
        ("Indicador", "DataReferencia", "tipoCalculo"),
    ),
    _focus(
        "top5-inflacao-12-meses",
        "ExpectativasMercadoTop5Inflacao12Meses",
        "Top 5 inflação nos próximos 12 meses",
        2001,
        ("Indicador", "Suavizada", "tipoCalculo"),
    ),
    _focus(
        "inflacao-24-meses",
        "ExpectativasMercadoInflacao24Meses",
        "inflação nos próximos 24 meses",
        2021,
        ("Indicador", "Suavizada", "baseCalculo"),
    ),
    _focus(
        "top5-inflacao-24-meses",
        "ExpectativasMercadoTop5Inflacao24Meses",
        "Top 5 inflação nos próximos 24 meses",
        2021,
        ("Indicador", "Suavizada", "tipoCalculo"),
    ),
    OlindaDataset(
        dataset="expectativas-datas-referencia",
        service_url=EXPECTATIVAS_URL,
        entity_set="DatasReferencia",
        name="Focus — datas de referência dos períodos",
    ),
)

# ``ConsultaUnificada`` traz ``codigoSegmento`` e ``codigoModalidade``, que
# ``TaxasJurosDiariaPorInicioPeriodo`` devolve nulos.
JUROS_DATASETS: tuple[OlindaDataset, ...] = (
    OlindaDataset(
        dataset="juros-mensal",
        service_url=TAXA_JUROS_URL,
        entity_set="TaxasJurosMensalPorMes",
        name="Taxas de juros — ranking mensal por instituição",
        key="anoMes",
        order=("Modalidade", "Posicao", "cnpj8"),
        start_year=2012,
        window_days=None,
        monthly_key=True,
    ),
    OlindaDataset(
        dataset="juros-diaria",
        service_url=TAXA_JUROS_URL,
        entity_set="ConsultaUnificada",
        name="Taxas de juros — ranking diário por instituição",
        key="InicioPeriodo",
        order=("FimPeriodo", "codigoSegmento", "codigoModalidade", "Posicao", "cnpj8"),
        start_year=2012,
    ),
    OlindaDataset(
        dataset="juros-parametros-consulta",
        service_url=TAXA_JUROS_URL,
        entity_set="ParametrosConsulta",
        name="Taxas de juros — segmentos e modalidades",
    ),
    OlindaDataset(
        dataset="juros-consulta-datas",
        service_url=TAXA_JUROS_URL,
        entity_set="ConsultaDatas",
        name="Taxas de juros — períodos de consulta",
    ),
)

OLINDA_ODATA_DATASETS: dict[str, OlindaDataset] = {
    d.dataset: d for d in (*EXPECTATIVAS_DATASETS, *JUROS_DATASETS)
}


def moeda_for_date(year: int, month: int) -> str:
    """Return official currency standard for a given date in Brazil."""
    key = (year, month)
    if key <= (1988, 12):
        return "Cz$"
    if key <= (1990, 2):
        return "NCz$"
    if key <= (1993, 7):
        return "Cr$"
    if key <= (1994, 6):
        return "CR$"
    return "R$"
