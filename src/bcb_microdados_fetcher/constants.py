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
AGENCIAS_URL = OLINDA_BASE + "/Informes_Agencias/versao/v1/odata"
PAGAMENTOS_URL = OLINDA_BASE + "/MPV_DadosAbertos/versao/v1/odata"
SICOR_URL = OLINDA_BASE + "/SICOR/versao/v2/odata"

#: Tamanho da página dos conjuntos de entidades (``$top``): o Olinda aceita 100 mil,
#: mas 20 mil linhas por página mantêm a resposta em poucos segundos.
OLINDA_PAGE_SIZE = 20_000
#: Linhas que uma consulta sem paginação pede (``$top``): o máximo que o Olinda aceita
#: nas funções dos meios de pagamento e nos meses do SICOR (acima disso o SICOR dá 500).
#: Resposta com tantas linhas é tratada como truncada.
OLINDA_CONSULTA_MAXIMA = 100_000
#: Janela de rebaixa do sync incremental: os últimos 14 dias antes da última data
#: já guardada voltam a ser baixados a cada execução (revisões retroativas).
JANELA_REBAIXA_DIAS = 14


#: Modos de leitura de um conjunto do Olinda (``OlindaDataset.modo``).
#:
#: - ``MODO_CHAVE``: conjunto de entidades com coluna de data (``key``); pagina por
#:   intervalo da chave. Sem ``key`` é a dimensão: baixada inteira, numa só consulta.
#: - ``MODO_FUNCAO``: função OData com um parâmetro "a partir de" (``param``) que a
#:   fonte trata como piso do período (``@trimestre='20141'`` devolve do 1º trimestre
#:   de 2014 em diante, em ordem que varia por função) e que **recusa** ``$filter``,
#:   ``$orderby`` e ``$skip`` com 500 (serviço de meios de pagamento). O ano se pede
#:   pelo piso e o que sobra de anos seguintes é descartado.
#: - ``MODO_ANO_MES``: conjunto de entidades sem coluna de data: o período são duas
#:   colunas de texto, ano (``key``) e mês (``month_key``). Cada mês é uma consulta
#:   (``$filter`` por ano e mês, até ``$top`` linhas); sem ``$skip``, que dá 500.
#: - ``MODO_RETRATO``: conjunto que só publica a posição vigente (um retrato por dia,
#:   com a data na própria linha, ``posicao``) e não guarda histórico. Uma consulta só,
#:   sem filtro; o arquivo do bruto é **um por data da posição** (a data vem da
#:   resposta, não do relógio) e o lake acumula um retrato por data.
MODO_CHAVE = "chave"
MODO_FUNCAO = "funcao"
MODO_ANO_MES = "ano-mes"
MODO_RETRATO = "retrato"


@dataclass(frozen=True)
class OlindaDataset:
    """Um conjunto OData do Olinda que vira um dataset do lake.

    O ``dataset`` é o nome único do conjunto: grupo do catálogo, pasta do bruto e
    dataset do lake (``expectativas-selic``).

    ``key`` é a coluna de data pela qual se pagina (intervalo de chave, nunca
    ``$skip``) e da qual vem a partição ``ano``; ``None`` marca uma dimensão
    (sem data, baixada inteira numa só consulta, sem partição). ``order`` são as
    colunas que, depois de ``key``, tornam a ordem total (a chave natural da linha).
    ``window_days`` é a janela de rebaixa do ano corrente; ``None`` rebaixa o ano
    inteiro a cada execução (conjuntos pequenos). ``monthly_key`` diz que ``key`` é
    ``AAAA-MM`` (e não ``AAAA-MM-DD``).

    ``modo`` diz como o ano se consulta (ver ``MODO_*``). Em ``MODO_FUNCAO``,
    ``entity_set`` é o nome da função, ``param`` o do seu parâmetro e ``param_start``
    o texto do piso do ano (``"{year}1"``: primeiro trimestre). Em ``MODO_ANO_MES``,
    ``key`` é o ano e ``month_key`` o mês (``window_days`` vira janela de rebaixa em
    meses, contada pelo último mês guardado). ``freeze_days`` é o prazo, depois de 31
    de dezembro, para congelar o ano (padrão: ``window_days``): dado que a fonte
    publica com defasagem (trimestral) precisa de prazo maior do que a janela. Em
    ``MODO_RETRATO``, ``posicao`` é a coluna da fonte com a data do retrato
    (``DD/MM/AAAA``, igual em todas as linhas da resposta) e ``key`` fica ``None``
    (não há filtro nem paginação).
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
    modo: str = MODO_CHAVE
    param: str | None = None
    param_start: str | None = None
    month_key: str | None = None
    freeze_days: int | None = None
    posicao: str | None = None

    @property
    def group(self) -> str:
        """O grupo do catálogo e a pasta do bruto: o próprio ``dataset``."""
        return self.dataset

    @property
    def url(self) -> str:
        """URL do conjunto de entidades (ou da função, com o parâmetro em alias)."""
        if self.modo == MODO_FUNCAO:
            return f"{self.service_url}/{self.entity_set}({self.param}=@{self.param})"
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

# Retrato diário das agências (``Informes_Agencias`` v1): o BCB só publica a posição
# vigente (``Posicao``, a data do retrato, hoje com dois dias de atraso); ``$filter``
# por outra data volta vazio. Uma consulta só; o fetcher acumula um retrato por data
# da posição (``MODO_RETRATO``): um arquivo do bruto por posição, uma partição
# ``ano``/``mes`` no lake. Sondado em 2026-12-25: 13.409 linhas, 5,9 MB, uma resposta.
AGENCIAS_DATASET = "agencias"
AGENCIAS_DATASETS: tuple[OlindaDataset, ...] = (
    OlindaDataset(
        dataset=AGENCIAS_DATASET,
        service_url=AGENCIAS_URL,
        entity_set="Agencias",
        name="Agências bancárias — retrato diário (Informes_Agencias)",
        modo=MODO_RETRATO,
        posicao="Posicao",
    ),
)

# Meios de pagamento (``MPV_DadosAbertos`` v1): 12 funções com parâmetro "a partir de"
# (ver ``MODO_FUNCAO``). Os nomes das funções são os da fonte; o dataset descreve o
# conteúdo (inferido dos campos: a fonte não documenta as siglas). ``start_year`` é o
# primeiro ano com dados (sondado em 2026-12-25). O trimestre chega ao Olinda como
# texto ``AAAAT`` (``'20253'``: 3º trimestre de 2025); ``MeiosdePagamentosMensalDA``
# usa ``AAAAMM``. Os dados saem com defasagem de um trimestre ou mais, por isso o ano
# só congela 200 dias depois de 31 de dezembro (``freeze_days``).


def _pagamentos(
    slug: str,
    funcao: str,
    name: str,
    start_year: int,
    *,
    key: str = "trimestre",
    param: str = "trimestre",
    param_start: str = "{year}1",
    freeze_days: int = 200,
) -> OlindaDataset:
    return OlindaDataset(
        dataset=f"pagamentos-{slug}",
        service_url=PAGAMENTOS_URL,
        entity_set=funcao,
        name=f"Meios de pagamento — {name}",
        key=key,
        start_year=start_year,
        window_days=None,
        modo=MODO_FUNCAO,
        param=param,
        param_start=param_start,
        freeze_days=freeze_days,
    )


PAGAMENTOS_DATASETS: tuple[OlindaDataset, ...] = (
    _pagamentos(
        "meios-mensal",
        "MeiosdePagamentosMensalDA",
        "valor e quantidade por instrumento (mensal)",
        2002,
        key="AnoMes",
        param="AnoMes",
        param_start="{year}01",
        freeze_days=90,
    ),
    _pagamentos(
        "meios-trimestral",
        "MeiosdePagamentosTrimestralDA",
        "valor e quantidade por instrumento (trimestral)",
        2015,
        key="datatrimestre",
    ),
    _pagamentos(
        "cartoes-transacoes",
        "Quantidadeetransacoesdecartoes",
        "cartões emitidos, ativos e transações",
        2011,
    ),
    _pagamentos(
        "cartoes-portador",
        "PORTADORDA",
        "cartões: anuidade e programas de recompensa",
        1999,
    ),
    _pagamentos(
        "cartoes-intercambio",
        "INTERCAMDA",
        "cartões: tarifa de intercâmbio",
        1999,
    ),
    _pagamentos(
        "cartoes-desconto",
        "DESCONTODA",
        "cartões: taxa de desconto cobrada do estabelecimento",
        1999,
    ),
    _pagamentos(
        "estabelecimentos-credenciados",
        "EstabCredTransDA",
        "estabelecimentos credenciados por bandeira",
        1999,
    ),
    _pagamentos(
        "estabelecimentos-uf",
        "INFRESTADA",
        "estabelecimentos por UF e forma de captura",
        2006,
    ),
    _pagamentos(
        "terminais-pos-uf",
        "INFRTERMDA",
        "terminais POS e PDV por UF",
        2006,
    ),
    _pagamentos(
        "terminais-atm",
        "ESTATATMDA",
        "terminais ATM por UF, função e localização",
        2006,
    ),
    _pagamentos(
        "operacoes-intrabancarias",
        "OPEINTRADA",
        "operações intrabancárias",
        2005,
    ),
    _pagamentos(
        "transacoes-canal",
        "TRANSOPADA",
        "transações por canal de acesso e produto",
        2005,
    ),
)

# Crédito rural por município (``SICOR`` v2, 17 conjuntos de entidades; só os três com
# município entram). Os campos de período são texto (``AnoEmissao`` ``'2018'``,
# ``MesEmissao`` ``'10'``); cada mês é uma consulta (``MODO_ANO_MES``). O 500 que o
# plano de janeiro registrou em ``CusteioMunicipioProduto`` era ``$top`` acima de
# 100 mil (e ``$skip``, que sempre dá 500); com ``$filter`` por ano e mês e
# ``$top=100000`` os três conjuntos respondem (sondado em 2026-12-25). Dados desde
# 2013-01; um mês tem de 13 a 45 mil linhas. ``window_days=92``: janela de rebaixa
# de três meses antes do último mês guardado (registros tardios).


def _sicor(slug: str, entity_set: str, name: str) -> OlindaDataset:
    return OlindaDataset(
        dataset=f"sicor-{slug}",
        service_url=SICOR_URL,
        entity_set=entity_set,
        name=f"Crédito rural (SICOR) — {name}",
        key="AnoEmissao",
        month_key="MesEmissao",
        start_year=2013,
        window_days=92,
        modo=MODO_ANO_MES,
        freeze_days=120,
    )


SICOR_DATASETS: tuple[OlindaDataset, ...] = (
    _sicor(
        "custeio-municipio-produto",
        "CusteioMunicipioProduto",
        "custeio por município e produto",
    ),
    _sicor(
        "investimento-municipio-produto",
        "InvestMunicipioProduto",
        "investimento por município e produto",
    ),
    _sicor(
        "municipio-finalidade",
        "CusteioInvestimentoComercialIndustrialSemFiltros",
        "custeio, investimento, comercialização e industrialização por município",
    ),
)

OLINDA_ODATA_DATASETS: dict[str, OlindaDataset] = {
    d.dataset: d
    for d in (
        *EXPECTATIVAS_DATASETS,
        *JUROS_DATASETS,
        *AGENCIAS_DATASETS,
        *PAGAMENTOS_DATASETS,
        *SICOR_DATASETS,
    )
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
