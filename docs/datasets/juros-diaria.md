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
  lake: {estado: convertido, particoes: [ano], chave: [ano, data_inicio_periodo, data_fim_periodo, codigo_segmento, codigo_modalidade, posicao], colunas: 11}
  unidades_de_medida:
    posicao: posição no ranking
    percentual_juros_ao_mes: "% ao mês"
    percentual_juros_ao_ano: "% ao ano"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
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
| Chave | `ano`, `data_inicio_periodo`, `data_fim_periodo`, `codigo_segmento`, `codigo_modalidade`, `posicao` |
| Colunas | 11 |
| Unidades de medida | `posicao`: posição no ranking; `percentual_juros_ao_mes`: % ao mês; `percentual_juros_ao_ano`: % ao ano |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o serviço Olinda `taxaJuros` v2 (`https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata/`), com 1 requisição por segundo ao host e pausa do host inteiro depois de um 429. A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`.
- Consulta o conjunto de entidades `ConsultaUnificada`, que traz `codigoSegmento` e `codigoModalidade`; o conjunto `TaxasJurosDiariaPorInicioPeriodo` devolve as mesmas linhas com esses dois campos nulos e não é coletado. A paginação é por intervalo de `InicioPeriodo` (`InicioPeriodo ge '<AAAA>-01-01' and InicioPeriodo le '<AAAA>-12-31'`, ordenado por `InicioPeriodo` e pela chave natural), em páginas de 20 mil linhas, nunca por `$skip`. Uma consulta de poucas linhas leva de 1 a 20 segundos.
- O sync é incremental: a cada execução baixa só os 14 dias antes do último `InicioPeriodo` guardado (nos anos novos, o ano inteiro) e troca essas linhas no bruto; anos fechados há mais de 14 dias e verificados depois disso ficam congelados. O arquivo só ganha versão nova se o conteúdo mudou.
- No bruto, cada ano é `juros-diaria/juros-diaria_<AAAA>@<AAAAMMDD>.json` (`{"value": [...]}`), com o sidecar `.manifest.json`. O carimbo `@AAAAMMDD` é o dia da coleta que mudou o conteúdo: sem mudança o arquivo vigente fica como está, e uma revisão da fonte grava uma versão nova do ano, sem apagar a anterior; o lake lê a mais recente.

## Conteúdo

- Uma linha por instituição, modalidade (de um segmento) e janela. Em 2026, até a janela de 2026-11-17, são 169.221 linhas em 223 inícios de janela, com 29 modalidades (17 de pessoa física e 12 de pessoa jurídica) e 206 instituições (conferido em 2026-12-09). A série começa em 2012-01, com cerca de 3,7 mil janelas e uma estimativa de 2 a 3 milhões de linhas até hoje.
- **Janelas.** `data_inicio_periodo` e `data_fim_periodo` delimitam a janela. As modalidades diárias usam janelas móveis de 5 dias úteis (de 4 a 10 dias corridos entre o início e o fim), uma por dia útil, que se sobrepõem; as seis modalidades mensais (financiamento imobiliário) usam o mês civil (`2026-01-01` a `2026-01-31`).
- Em 2026, 312 linhas têm taxa 0,00 (11 modalidades): a fonte publica o zero, e o lake o mantém.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_inicio_periodo` | `InicioPeriodo` / `inicioPeriodo` | data | Primeiro dia do período da consulta (a semana de coleta das taxas médias). | — | 2026 |
| `data_fim_periodo` | `FimPeriodo` / `fimPeriodo` | data | Último dia do período da consulta. | — | 2026 |
| `codigo_segmento` | `codigoSegmento` | texto | Código do segmento de clientes (por exemplo 1 para pessoa física e 2 para pessoa jurídica), como a fonte publica. | — | 2026 |
| `nome_segmento` | `Segmento` / `segmento` | texto | Nome do segmento de clientes (Pessoa Física, Pessoa Jurídica). | — | 2026 |
| `codigo_modalidade` | `codigoModalidade` | texto | Código da modalidade de crédito, como a fonte publica (texto numérico). | — | 2026 |
| `nome_modalidade` | `Modalidade` / `modalidade` | texto | Nome da modalidade de crédito, incluindo o indexador (por exemplo Financiamento imobiliário com taxas de mercado - Prefixado). | — | 2026 |
| `posicao` | `Posicao` | inteiro | Posição da instituição no ranking de taxas da modalidade (1 é a menor taxa). | — | 2026 |
| `nome_instituicao_financeira` | `InstituicaoFinanceira` | texto | Nome da instituição financeira, como a fonte publica. | — | 2026 |
| `percentual_juros_ao_mes` | `TaxaJurosAoMes` | número | Taxa média de juros ao mês da instituição na modalidade e no período. | % ao mês | 2026 |
| `percentual_juros_ao_ano` | `TaxaJurosAoAno` | número | Taxa média de juros ao ano da instituição na modalidade e no período. | % ao ano | 2026 |
| `cnpj_basico` | `cnpj8` | texto | CNPJ básico (8 primeiros dígitos) da instituição financeira, com zeros à esquerda. | — | 2026 |

## No lake

- Dataset `bcb-microdados/juros-diaria`, particionado por `ano` (o ano de `InicioPeriodo`); um Parquet por ano do bruto.
- O Parquet é tipado pelo contrato de colunas `contratos/juros-diaria.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Nenhuma coluna da fonte é descartada. `data_inicio_periodo` e `data_fim_periodo` são datas; `codigo_segmento`, `codigo_modalidade` e `cnpj_basico` ficam texto (códigos); `posicao`, inteiro de 32 bits; as taxas (`percentual_juros_ao_mes`, `percentual_juros_ao_ano`), ponto flutuante de 64 bits, em % (a taxa de 1,48 ao mês chega como `1.48`).
- Uma janela que começa num ano e termina no seguinte fica no ano do início.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `inicio_periodo` → `data_inicio_periodo`, `fim_periodo` → `data_fim_periodo`, `segmento` → `nome_segmento`, `modalidade` → `nome_modalidade`, `instituicao_financeira` → `nome_instituicao_financeira`, `taxa_juros_ao_mes` → `percentual_juros_ao_mes`, `taxa_juros_ao_ano` → `percentual_juros_ao_ano`, `cnpj8` → `cnpj_basico`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **As janelas se sobrepõem.** Cada dia útil começa uma janela de 5 dias úteis, então a mesma operação entra em várias janelas. Não some linhas de janelas diferentes; para uma série, escolha uma instituição e uma modalidade e acompanhe `data_inicio_periodo`.
- **Inclui as modalidades mensais.** As seis de financiamento imobiliário aparecem com janela de um mês civil e repetem os dados de `juros-mensal` (38 de 38 linhas iguais em 2026-01, conferido em 2026-12-09). Filtre `nome_modalidade` ou a duração da janela para separar.
- **O ranking é por modalidade e janela.** `posicao` 1 é a menor taxa; a quantidade de instituições varia (até 87 posições numa modalidade em 2026).
- **Taxas zero e muito baixas existem na fonte.** Em 2026 há 312 linhas com taxa 0,00; confira antes de usar a menor taxa como referência de mercado.
- **A chave é `data_inicio_periodo`, `data_fim_periodo`, `codigo_segmento`, `codigo_modalidade` e `posicao`.** O nome da instituição não identifica a linha: o mesmo `cnpj_basico` pode aparecer em modalidades e segmentos diferentes.
- **Não é a taxa média do sistema.** O BCB publica a taxa média por instituição; a taxa média de uma modalidade no mercado vem do SGS e da estatística monetária.

## Exemplos

Menor taxa de juros do cartão de crédito rotativo (pessoa física) na janela mais recente:

```python
import polars as pl

df = pl.scan_parquet(
    "lake/bcb-microdados/juros-diaria/**/*.parquet", hive_partitioning=True
)
ultima = df.select(pl.col("data_inicio_periodo").max()).collect().item()
ranking = (
    df.filter(
        (pl.col("data_inicio_periodo") == ultima)
        & (pl.col("codigo_segmento") == "1")
        & (pl.col("nome_modalidade").str.contains("rotativo total"))
    )
    .select("posicao", "nome_instituicao_financeira", "percentual_juros_ao_mes")
    .sort("posicao")
    .head(5)
    .collect()
)
```

## Referências

- Conjunto "Taxas de juros de operações de crédito por instituição financeira" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
- Especificação do serviço Olinda `taxaJuros` v2 (Swagger): https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/swagger-ui3#/
- Taxas de juros (BCB): https://www.bcb.gov.br/estatisticas/taxasjuros
