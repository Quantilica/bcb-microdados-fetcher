---
dataset:
  id: juros-diaria
  fonte: bcb-microdados
  titulo: "Taxas de juros: ranking diário por instituição"
  resumo: Taxa média de juros por instituição financeira, segmento e modalidade, em janelas móveis de 5 dias úteis, com a posição da instituição no ranking.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: diária, nos dias úteis
  cobertura: {inicio: 2012-01, fim: em-curso}
  unidade: uma instituição financeira em uma modalidade de um segmento em uma janela, com a taxa e a posição no ranking
  granularidade: {espacial: instituição financeira, temporal: janela de 5 dias úteis (ou mês, nas modalidades mensais)}
  formato_bruto: JSON da API OData Olinda (taxaJuros v2, conjunto de entidades ConsultaUnificada), um arquivo por ano do início da janela
  lake: {estado: convertido, particoes: [ano], chave: [ano, inicio_periodo, fim_periodo, codigo_segmento, codigo_modalidade, posicao], colunas: 11}
  unidades_de_medida:
    posicao: posição no ranking
    taxa_juros_ao_mes: "% ao mês"
    taxa_juros_ao_ano: "% ao ano"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.7.2
---

# Taxas de juros: ranking diário por instituição

## Resumo

Taxas médias de juros por instituição financeira em janelas móveis de 5 dias úteis, por segmento (pessoa física ou jurídica) e modalidade de crédito, com a posição da instituição no ranking de taxas. Vem da consulta unificada do BCB, que também inclui as modalidades mensais.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/juros-diaria` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | diária, nos dias úteis |
| Cobertura | 2012-01 a em-curso |
| Unidade (uma linha) | uma instituição financeira em uma modalidade de um segmento em uma janela, com a taxa e a posição no ranking |
| Granularidade | espacial: instituição financeira; temporal: janela de 5 dias úteis (ou mês |
| Formato bruto | JSON da API OData Olinda (taxaJuros v2, conjunto de entidades ConsultaUnificada), um arquivo por ano do início da janela |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `inicio_periodo`, `fim_periodo`, `codigo_segmento`, `codigo_modalidade`, `posicao` |
| Colunas | 11 |
| Unidades de medida | `posicao`: posição no ranking; `taxa_juros_ao_mes`: % ao mês; `taxa_juros_ao_ano`: % ao ano |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.7.2 |

## Origem e coleta

- O fetcher consulta o serviço Olinda `taxaJuros` v2 (`https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata/`), com 1 requisição por segundo ao host e pausa do host inteiro depois de um 429. A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`.
- Consulta o conjunto de entidades `ConsultaUnificada`, que traz `codigoSegmento` e `codigoModalidade`; o conjunto `TaxasJurosDiariaPorInicioPeriodo` devolve as mesmas linhas com esses dois campos nulos e não é coletado. A paginação é por intervalo de `InicioPeriodo` (`InicioPeriodo ge '<AAAA>-01-01' and InicioPeriodo le '<AAAA>-12-31'`, ordenado por `InicioPeriodo` e pela chave natural), em páginas de 20 mil linhas, nunca por `$skip`. Uma consulta de poucas linhas leva de 1 a 20 segundos.
- O sync é incremental: a cada execução baixa só os 14 dias antes do último `InicioPeriodo` guardado (nos anos novos, o ano inteiro) e troca essas linhas no bruto; anos fechados há mais de 14 dias e verificados depois disso ficam congelados. O arquivo só ganha versão nova se o conteúdo mudou.
- No bruto, cada ano é `juros-diaria/juros-diaria_<AAAA>@<AAAAMMDD>.json` (`{"value": [...]}`), com o sidecar `.manifest.json`. O carimbo `@AAAAMMDD` é o dia da coleta que mudou o conteúdo: sem mudança o arquivo vigente fica como está, e uma revisão da fonte grava uma versão nova do ano, sem apagar a anterior; o lake lê a mais recente.

## Conteúdo

- Uma linha por instituição, modalidade (de um segmento) e janela. Em 2026, até a janela de 2026-11-17, são 169.221 linhas em 223 inícios de janela, com 29 modalidades (17 de pessoa física e 12 de pessoa jurídica) e 206 instituições (conferido em 2026-12-09). A série começa em 2012-01, com cerca de 3,7 mil janelas e uma estimativa de 2 a 3 milhões de linhas até hoje.
- **Janelas.** `inicio_periodo` e `fim_periodo` delimitam a janela. As modalidades diárias usam janelas móveis de 5 dias úteis (de 4 a 10 dias corridos entre o início e o fim), uma por dia útil, que se sobrepõem; as seis modalidades mensais (financiamento imobiliário) usam o mês civil (`2026-01-01` a `2026-01-31`).
- Em 2026, 312 linhas têm taxa 0,00 (11 modalidades): a fonte publica o zero, e o lake o mantém.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `inicio_periodo` | `InicioPeriodo` | data | Primeiro dia da janela | AAAA-MM-DD | todo |
| `fim_periodo` | `FimPeriodo` | data | Último dia da janela | AAAA-MM-DD | todo |
| `codigo_segmento` | `codigoSegmento` | texto | Código do segmento do cliente | `1` pessoa física, `2` pessoa jurídica | todo |
| `segmento` | `Segmento` | texto | Segmento do cliente | `Pessoa Física`, `Pessoa Jurídica` | todo |
| `codigo_modalidade` | `codigoModalidade` | texto | Código da modalidade de crédito (ver `juros-parametros-consulta`) | por exemplo `204101` | todo |
| `modalidade` | `Modalidade` | texto | Modalidade de crédito | 29 valores | todo |
| `posicao` | `Posicao` | inteiro | Posição da instituição no ranking de taxas da modalidade e da janela (1 é a menor taxa) | posição | todo |
| `instituicao_financeira` | `InstituicaoFinanceira` | texto | Nome da instituição financeira | — | todo |
| `taxa_juros_ao_mes` | `TaxaJurosAoMes` | decimal | Taxa média de juros, ponderada pelos valores contratados (segundo a fonte), com os encargos fiscais e operacionais | % ao mês | todo |
| `taxa_juros_ao_ano` | `TaxaJurosAoAno` | decimal | Taxa média de juros equivalente | % ao ano | todo |
| `cnpj8` | `cnpj8` | texto | Os 8 primeiros dígitos do CNPJ da instituição (a raiz) | 8 dígitos | todo |
| `ano` | `InicioPeriodo` (ano) | inteiro | Ano do início da janela | — | todo |

## No lake

- Dataset `bcb-microdados/juros-diaria`, particionado por `ano` (o ano de `InicioPeriodo`); um Parquet por ano do bruto.
- Nenhuma coluna da fonte é descartada. As duas datas viram data; `codigo_segmento`, `codigo_modalidade` e `cnpj8` ficam texto (códigos); `posicao`, inteiro; as taxas, ponto flutuante.
- Uma janela que começa num ano e termina no seguinte fica no ano do início.

## Cuidados de uso

- **As janelas se sobrepõem.** Cada dia útil começa uma janela de 5 dias úteis, então a mesma operação entra em várias janelas. Não some linhas de janelas diferentes; para uma série, escolha uma instituição e uma modalidade e acompanhe `inicio_periodo`.
- **Inclui as modalidades mensais.** As seis de financiamento imobiliário aparecem com janela de um mês civil e repetem os dados de `juros-mensal` (38 de 38 linhas iguais em 2026-01, conferido em 2026-12-09). Filtre `modalidade` ou a duração da janela para separar.
- **O ranking é por modalidade e janela.** `posicao` 1 é a menor taxa; a quantidade de instituições varia (até 87 posições numa modalidade em 2026).
- **Taxas zero e muito baixas existem na fonte.** Em 2026 há 312 linhas com taxa 0,00; confira antes de usar a menor taxa como referência de mercado.
- **A chave é `inicio_periodo`, `fim_periodo`, `codigo_segmento`, `codigo_modalidade` e `posicao`.** O nome da instituição não identifica a linha: o mesmo `cnpj8` pode aparecer em modalidades e segmentos diferentes.
- **Não é a taxa média do sistema.** O BCB publica a taxa média por instituição; a taxa média de uma modalidade no mercado vem do SGS e da estatística monetária.

## Exemplos

Menor taxa de juros do cartão de crédito rotativo (pessoa física) na janela mais recente:

```python
import polars as pl

df = pl.scan_parquet(
    "lake/bcb-microdados/juros-diaria/**/*.parquet", hive_partitioning=True
)
ultima = df.select(pl.col("inicio_periodo").max()).collect().item()
ranking = (
    df.filter(
        (pl.col("inicio_periodo") == ultima)
        & (pl.col("codigo_segmento") == "1")
        & (pl.col("modalidade").str.contains("rotativo total"))
    )
    .select("posicao", "instituicao_financeira", "taxa_juros_ao_mes")
    .sort("posicao")
    .head(5)
    .collect()
)
```

## Referências

- Conjunto "Taxas de juros de operações de crédito por instituição financeira" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
- Especificação do serviço Olinda `taxaJuros` v2 (Swagger): https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/swagger-ui3#/
- Taxas de juros (BCB): https://www.bcb.gov.br/estatisticas/taxasjuros
