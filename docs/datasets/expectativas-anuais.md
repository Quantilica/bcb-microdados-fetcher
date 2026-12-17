---
dataset:
  id: expectativas-anuais
  fonte: bcb-microdados
  titulo: "Focus: expectativas de mercado anuais"
  resumo: Estatísticas diárias das expectativas das instituições para indicadores macroeconômicos com referência anual (inflação, PIB, câmbio, contas externas e fiscais).
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: diária, nos dias úteis; o relatório Focus sai às segundas-feiras
  cobertura: {inicio: 1999-04, fim: em-curso}
  unidade: uma estatística de um indicador (e do detalhe, na Balança comercial), para um ano de referência, calculada em uma data, com uma base de cálculo
  granularidade: {espacial: Brasil, temporal: dia útil de cálculo}
  formato_bruto: JSON da API OData Olinda (Expectativas v1, conjunto de entidades ExpectativasMercadoAnuais), um arquivo por ano da data de cálculo
  lake: {estado: convertido, particoes: [ano], chave: [ano, data_expectativa, indicador, indicador_detalhe, ano_projetado, codigo_base_calculo], colunas: 11}
  unidades_de_medida:
    media: varia com o indicador (ver Cuidados de uso)
    mediana: varia com o indicador (ver Cuidados de uso)
    desvio_padrao: varia com o indicador (ver Cuidados de uso)
    minimo: varia com o indicador (ver Cuidados de uso)
    maximo: varia com o indicador (ver Cuidados de uso)
    quantidade_respondentes: instituições
  dados_pessoais: nenhum
  eras:
    - {desde: 2014-01, mudanca: "desde 2014-01-02 a fonte informa `quantidade_respondentes` e publica `codigo_base_calculo` = 1 além de 0"}
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Focus: expectativas de mercado anuais

## Resumo

Estatísticas diárias das expectativas das instituições para indicadores macroeconômicos com referência anual (inflação, PIB, câmbio, contas externas e fiscais). É um dos 13 conjuntos de entidades do serviço `Expectativas` do Olinda; o conjunto completo do Focus está nos datasets `expectativas-*` da fonte (ver o [README da fonte](../README.md)).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/expectativas-anuais` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | diária, nos dias úteis; o relatório Focus sai às segundas-feiras |
| Cobertura | 1999-04 a em-curso |
| Unidade (uma linha) | uma estatística de um indicador (e do detalhe, na Balança comercial), para um ano de referência, calculada em uma data, com uma base de cálculo |
| Granularidade | espacial: Brasil; temporal: dia útil de cálculo |
| Formato bruto | JSON da API OData Olinda (Expectativas v1, conjunto de entidades ExpectativasMercadoAnuais), um arquivo por ano da data de cálculo |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `data_expectativa`, `indicador`, `indicador_detalhe`, `ano_projetado`, `codigo_base_calculo` |
| Colunas | 11 |
| Unidades de medida | `media`: varia com o indicador (ver Cuidados de uso); `mediana`: varia com o indicador (ver Cuidados de uso); `desvio_padrao`: varia com o indicador (ver Cuidados de uso); `minimo`: varia com o indicador (ver Cuidados de uso); `maximo`: varia com o indicador (ver Cuidados de uso); `quantidade_respondentes`: instituições |
| Dados pessoais | nenhum |
| Eras | 2014-01: desde 2014-01-02 a fonte informa `quantidade_respondentes` e publica `codigo_base_calculo` = 1 além de 0 |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `ExpectativasMercadoAnuais` do serviço Olinda `Expectativas` v1 (`https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais`), um ano da `Data` por arquivo, em páginas de 20 mil linhas e por intervalo de chave: `$filter=Data ge '<início da janela>' and Data le '<AAAA>-12-31'` ordenado por `Data` e pela chave natural (`indicador, indicador_detalhe, data_referencia, base_calculo`), nunca por `$skip` (a API fica muito lenta em deslocamentos altos: uma página final levou mais de 8 minutos). A latência de cada requisição varia de décimos de segundo a alguns segundos (de 5 a 10 s até em `$top=1` na sondagem de 2026-10); o fetcher espaça as requisições em 1 s e pausa o host inteiro depois de um 429.
- A API não responde a `HEAD` (403) nem a `/$count` e não manda `ETag` nem `Last-Modified`; por isso o frescor sai do arquivo local: anos fechados há mais de 14 dias e verificados depois disso ficam congelados, e o ano corrente é verificado uma vez por dia.
- O sync é incremental: a cada execução baixa só a janela dos 14 dias antes da última data guardada (nos anos novos, o ano inteiro) e troca no arquivo as linhas dessa janela. O arquivo só ganha versão nova se o conteúdo mudou; sem mudança, o arquivo vigente e o hash do bruto ficam iguais e o lake não reconverte.
- No bruto, cada ano é `expectativas-anuais/expectativas-anuais_<AAAA>@<AAAAMMDD>.json` (`{"value": [...]}`, uma linha por linha, ordenado por data e chave), com o sidecar `.manifest.json` do ano. O carimbo `@AAAAMMDD` é o dia da coleta que mudou o conteúdo: sem mudança o arquivo vigente fica como está, e uma revisão da fonte grava uma versão nova do ano, sem apagar a anterior; o lake lê a mais recente. O conjunto de entidades `ExpectativasMercadoInstituicoes` existe só como tipo no `$metadata` (devolve 400 como conjunto): não há microdado por instituição.

## Conteúdo

- Uma estatística de um indicador (e do detalhe, na Balança comercial), para um ano de referência, calculada em uma data, com uma base de cálculo. Cerca de 1,07 milhão de linhas em 2026-10 (1.067.533), desde 1999-04.
- Em 2026, até 2026-12-04, o ano tem 73.904 linhas em 231 datas de cálculo (conferido em 2026-12-09).
- Indicadores: `Balança comercial`, `Câmbio`, `Conta corrente`, `Dívida bruta do governo geral`, `Dívida líquida do setor público`, `IGP-DI`, `IGP-M`, `INPC`, `Investimento direto no país`, `IPCA` e suas aberturas, `PIB Total` e suas aberturas, `Produção industrial`, `Resultado nominal`, `Resultado primário`, `Selic`, `Taxa de desocupação` (26 indicadores em 2026).
- `ano_projetado`: `AAAA`, por exemplo `2028`.
- Eras: desde 2014-01-02 a fonte informa `quantidade_respondentes` e publica `codigo_base_calculo` = 1 além de 0 (consultado na fonte em 2026-12-09).

## Variáveis

As descrições vêm da especificação Swagger do serviço Olinda `Expectativas` v1.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `indicador` | `Indicador` | texto | Indicador macroeconômico pesquisado (IPCA, PIB Total, Câmbio, Selic e outros), como a fonte publica. | — | 1999 a 2026 |
| `indicador_detalhe` | `IndicadorDetalhe` | texto | Detalhe do indicador: só a Balança comercial o traz (Exportações, Importações, Saldo); nulo nos demais. | — | 1999 a 2026 |
| `data_expectativa` | `Data` | data | Dia útil em que a estatística das expectativas foi calculada (campo Data da fonte). Coincide com a partição ano. | — | 1999 a 2026 |
| `ano_projetado` | `DataReferencia` | inteiro | Ano para o qual a estatística é esperada (período projetado), por exemplo 2028. | — | 1999 a 2026 |
| `media` | `Media` | número | Média das expectativas das instituições credenciadas. A unidade depende do indicador. | — | 1999 a 2026 |
| `mediana` | `Mediana` | número | Mediana das expectativas. A unidade depende do indicador. | — | 1999 a 2026 |
| `desvio_padrao` | `DesvioPadrao` | número | Desvio padrão das expectativas. A unidade depende do indicador. | — | 1999 a 2026 |
| `minimo` | `Minimo` | número | Menor expectativa informada. A unidade depende do indicador. | — | 1999 a 2026 |
| `maximo` | `Maximo` | número | Maior expectativa informada. A unidade depende do indicador. | — | 1999 a 2026 |
| `quantidade_respondentes` | `numeroRespondentes` | inteiro | Número de instituições credenciadas que informaram expectativa. Nulo antes de 2014-01-02, quando a fonte passou a informá-lo. | instituições | 1999 a 2026 |
| `codigo_base_calculo` | `baseCalculo` | texto | Prazo de validade das expectativas usadas no cálculo, como código: 0 são as expectativas dos últimos 30 dias e 1, as dos últimos 4 dias úteis (o valor 1 só existe desde 2014-01-02). Faz parte da chave: sem escolher a base, as linhas contam em dobro. | — | 1999 a 2026 |

## No lake

- Dataset `bcb-microdados/expectativas-anuais`, particionado por `ano` (o ano de `Data`); um Parquet por ano do bruto.
- O Parquet é tipado pelo contrato de colunas `contratos/expectativas-anuais.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Nenhuma coluna da fonte é descartada. Os nomes seguem o contrato (`Data` vira `data_expectativa`, `baseCalculo`, `codigo_base_calculo`, `numeroRespondentes`, `quantidade_respondentes`); a fonte escreve alguns nomes com maiúscula inicial e outros em minúsculas conforme o conjunto e o ano, e o casamento ignora a caixa.
- `data_expectativa` é data; `media`, `mediana`, `desvio_padrao`, `minimo` e `maximo` são ponto flutuante de 64 bits; `quantidade_respondentes` é inteiro de 32 bits; `codigo_base_calculo` é texto (`0` ou `1`, um código e não uma contagem); `ano_projetado` é inteiro de 32 bits (o ano `AAAA`); o resto, texto.
- Os valores `media`, `mediana`, `minimo` e `maximo` chegam como estão: o conversor não filtra nem arredonda.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `data` → `data_expectativa`, `numero_respondentes` → `quantidade_respondentes`, `base_calculo` → `codigo_base_calculo`, `data_referencia` → `ano_projetado`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **A unidade depende do indicador.** `media`, `mediana`, `desvio_padrao`, `minimo` e `maximo` estão em unidades que mudam com o indicador (por exemplo, % para inflação, PIB, desocupação e Selic; R$/US$ para o câmbio; US$ bilhões para balança comercial, conta corrente e investimento direto; % do PIB para dívidas e resultados fiscais, segundo o relatório Focus: a API não traz a unidade). Compare só valores do mesmo `indicador` (e, nos anuais, do mesmo `indicador_detalhe`).
- **`codigo_base_calculo` quase duplica as linhas e faz parte da chave.** Desde 2014-01-02 cada estatística sai duas vezes na mesma data, uma com `codigo_base_calculo` = 0 (expectativas dos últimos 30 dias) e outra com 1 (dos últimos 4 dias úteis). Somar ou contar as linhas sem escolher a base conta tudo em dobro. Use sempre um filtro explícito de `codigo_base_calculo` (conferido em 2026-12-09 nos dados de 73.904 linhas de 2026, 231 datas).
- **`indicador_detalhe` só existe na Balança comercial.** Segundo a fonte, ele detalha a Balança comercial (`Exportações`, `Importações`, `Saldo`); nos demais indicadores vem nulo (67.897 das 74.827 linhas das amostras conferidas, 1999 e 2026, em 2026-12-09). Filtrar por ele sem tratar o nulo descarta quase tudo.
- **Duas datas por linha.** `data_expectativa` é o dia do cálculo; `ano_projetado` é o período projetado, que pode estar anos à frente do dia. Para a série de um mesmo período de referência ao longo do tempo, filtre `ano_projetado`; para a curva de um dia, filtre `data_expectativa`.
- **Revisões retroativas.** O fetcher rebaixa a cada execução os 14 dias que antecedem a última data guardada e troca essas linhas no bruto, para pegar revisões; a fonte não informa quando revisa (não há `ETag` nem `Last-Modified`), e as revisões antigas fora da janela só entram com uma carga completa (`sync --force`).

## Exemplos

Evolução da mediana da expectativa de IPCA para o ano seguinte, ao longo do último ano:

```python
import polars as pl

df = pl.scan_parquet(
    "lake/bcb-microdados/expectativas-anuais/**/*.parquet", hive_partitioning=True
)
ultimo = df.select(pl.col("data_expectativa").max()).collect().item()
alvo = str(ultimo.year + 1)
serie = (
    df.filter(
        (pl.col("indicador") == "IPCA")
        & (pl.col("ano_projetado") == alvo)
        & (pl.col("codigo_base_calculo") == "1")
        & (pl.col("data_expectativa") >= pl.date(ultimo.year, 1, 1))
    )
    .select("data_expectativa", "mediana")
    .sort("data_expectativa")
    .collect()
)
```

## Referências

- Conjunto "Expectativas de Mercado" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
- Especificação do serviço Olinda `Expectativas` v1 (Swagger): https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/swagger-ui3#/
- Relatório Focus (BCB): https://www.bcb.gov.br/publicacoes/focus
- Consulta das séries estatísticas do Focus (BCB): https://www3.bcb.gov.br/expectativas2/#/consultaSeriesEstatisticas
