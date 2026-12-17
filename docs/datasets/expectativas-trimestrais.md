---
dataset:
  id: expectativas-trimestrais
  fonte: bcb-microdados
  titulo: "Focus: expectativas de mercado trimestrais"
  resumo: Estatísticas diárias das expectativas das instituições para indicadores com referência trimestral (PIB, IPCA e aberturas, câmbio e desocupação).
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: diária, nos dias úteis; o relatório Focus sai às segundas-feiras
  cobertura: {inicio: 2001-11, fim: em-curso}
  unidade: uma estatística de um indicador, para um trimestre de referência, calculada em uma data, com uma base de cálculo
  granularidade: {espacial: Brasil, temporal: dia útil de cálculo}
  formato_bruto: JSON da API OData Olinda (Expectativas v1, conjunto de entidades ExpectativasMercadoTrimestrais), um arquivo por ano da data de cálculo
  lake: {estado: convertido, particoes: [ano], chave: [ano, data_expectativa, indicador, trimestre_projetado, codigo_base_calculo], colunas: 10}
  unidades_de_medida:
    media: varia com o indicador (ver Cuidados de uso)
    mediana: varia com o indicador (ver Cuidados de uso)
    desvio_padrao: varia com o indicador (ver Cuidados de uso)
    minimo: varia com o indicador (ver Cuidados de uso)
    maximo: varia com o indicador (ver Cuidados de uso)
    quantidade_respondentes: instituições
  dados_pessoais: nenhum
  eras:
    - {desde: 2014-01, mudanca: "desde 2014-01-02 a fonte informa `quantidade_respondentes`"}
    - {desde: 2021-03, mudanca: "desde 2021-03-31 a fonte publica `codigo_base_calculo` = 1 além de 0"}
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Focus: expectativas de mercado trimestrais

## Resumo

Estatísticas diárias das expectativas das instituições para indicadores com referência trimestral (PIB, IPCA e aberturas, câmbio e desocupação). É um dos 13 conjuntos de entidades do serviço `Expectativas` do Olinda; o conjunto completo do Focus está nos datasets `expectativas-*` da fonte (ver o [README da fonte](../README.md)).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/expectativas-trimestrais` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | diária, nos dias úteis; o relatório Focus sai às segundas-feiras |
| Cobertura | 2001-11 a em-curso |
| Unidade (uma linha) | uma estatística de um indicador, para um trimestre de referência, calculada em uma data, com uma base de cálculo |
| Granularidade | espacial: Brasil; temporal: dia útil de cálculo |
| Formato bruto | JSON da API OData Olinda (Expectativas v1, conjunto de entidades ExpectativasMercadoTrimestrais), um arquivo por ano da data de cálculo |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `data_expectativa`, `indicador`, `trimestre_projetado`, `codigo_base_calculo` |
| Colunas | 10 |
| Unidades de medida | `media`: varia com o indicador (ver Cuidados de uso); `mediana`: varia com o indicador (ver Cuidados de uso); `desvio_padrao`: varia com o indicador (ver Cuidados de uso); `minimo`: varia com o indicador (ver Cuidados de uso); `maximo`: varia com o indicador (ver Cuidados de uso); `quantidade_respondentes`: instituições |
| Dados pessoais | nenhum |
| Eras | 2014-01: desde 2014-01-02 a fonte informa `quantidade_respondentes`; 2021-03: desde 2021-03-31 a fonte publica `codigo_base_calculo` = 1 além de 0 |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `ExpectativasMercadoTrimestrais` do serviço Olinda `Expectativas` v1 (`https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoTrimestrais`), um ano da `Data` por arquivo, em páginas de 20 mil linhas e por intervalo de chave: `$filter=Data ge '<início da janela>' and Data le '<AAAA>-12-31'` ordenado por `Data` e pela chave natural (`indicador, data_referencia, base_calculo`), nunca por `$skip` (a API fica muito lenta em deslocamentos altos: uma página final levou mais de 8 minutos). A latência de cada requisição varia de décimos de segundo a alguns segundos (de 5 a 10 s até em `$top=1` na sondagem de 2026-10); o fetcher espaça as requisições em 1 s e pausa o host inteiro depois de um 429.
- A API não responde a `HEAD` (403) nem a `/$count` e não manda `ETag` nem `Last-Modified`; por isso o frescor sai do arquivo local: anos fechados há mais de 14 dias e verificados depois disso ficam congelados, e o ano corrente é verificado uma vez por dia.
- O sync é incremental: a cada execução baixa só a janela dos 14 dias antes da última data guardada (nos anos novos, o ano inteiro) e troca no arquivo as linhas dessa janela. O arquivo só ganha versão nova se o conteúdo mudou; sem mudança, o arquivo vigente e o hash do bruto ficam iguais e o lake não reconverte.
- No bruto, cada ano é `expectativas-trimestrais/expectativas-trimestrais_<AAAA>@<AAAAMMDD>.json` (`{"value": [...]}`, uma linha por linha, ordenado por data e chave), com o sidecar `.manifest.json` do ano. O carimbo `@AAAAMMDD` é o dia da coleta que mudou o conteúdo: sem mudança o arquivo vigente fica como está, e uma revisão da fonte grava uma versão nova do ano, sem apagar a anterior; o lake lê a mais recente. O conjunto de entidades `ExpectativasMercadoInstituicoes` existe só como tipo no `$metadata` (devolve 400 como conjunto): não há microdado por instituição.

## Conteúdo

- Uma estatística de um indicador, para um trimestre de referência, calculada em uma data, com uma base de cálculo. Cerca de 296 mil linhas em 2026-10 (295.604), desde 2001-11.
- Em 2026, até 2026-12-04, o ano tem 32.340 linhas em 231 datas de cálculo (conferido em 2026-12-09).
- Indicadores: `Câmbio`, `IPCA` e suas aberturas, `PIB Agropecuária`, `PIB Indústria`, `PIB Serviços`, `PIB Total`, `Taxa de desocupação`.
- `trimestre_projetado`: `T/AAAA`, por exemplo `3/2026` (o trimestre sem zero à esquerda).
- Eras: desde 2014-01-02 a fonte informa `quantidade_respondentes`; desde 2021-03-31 a fonte publica `codigo_base_calculo` = 1 além de 0 (consultado na fonte em 2026-12-09).

## Variáveis

As descrições vêm da especificação Swagger do serviço Olinda `Expectativas` v1.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `indicador` | `Indicador` | texto | Indicador macroeconômico pesquisado (IPCA, PIB Total, Câmbio, Selic e outros), como a fonte publica. | — | 2001 a 2026 |
| `data_expectativa` | `Data` | data | Dia útil em que a estatística das expectativas foi calculada (campo Data da fonte). Coincide com a partição ano. | — | 2001 a 2026 |
| `trimestre_projetado` | `DataReferencia` | texto | Trimestre para o qual a estatística é esperada, no texto da fonte T/AAAA (por exemplo 1/2026 é o primeiro trimestre de 2026). | — | 2001 a 2026 |
| `media` | `Media` | número | Média das expectativas das instituições credenciadas. A unidade depende do indicador. | — | 2001 a 2026 |
| `mediana` | `Mediana` | número | Mediana das expectativas. A unidade depende do indicador. | — | 2001 a 2026 |
| `desvio_padrao` | `DesvioPadrao` | número | Desvio padrão das expectativas. A unidade depende do indicador. | — | 2001 a 2026 |
| `minimo` | `Minimo` | número | Menor expectativa informada. A unidade depende do indicador. | — | 2001 a 2026 |
| `maximo` | `Maximo` | número | Maior expectativa informada. A unidade depende do indicador. | — | 2001 a 2026 |
| `quantidade_respondentes` | `numeroRespondentes` | inteiro | Número de instituições credenciadas que informaram expectativa. Nulo antes de 2014-01-02, quando a fonte passou a informá-lo. | instituições | 2001 a 2026 |
| `codigo_base_calculo` | `baseCalculo` | texto | Prazo de validade das expectativas usadas no cálculo, como código: 0 são as expectativas dos últimos 30 dias e 1, as dos últimos 4 dias úteis (o valor 1 só existe desde 2014-01-02). Faz parte da chave: sem escolher a base, as linhas contam em dobro. | — | 2001 a 2026 |

## No lake

- Dataset `bcb-microdados/expectativas-trimestrais`, particionado por `ano` (o ano de `Data`); um Parquet por ano do bruto.
- O Parquet é tipado pelo contrato de colunas `contratos/expectativas-trimestrais.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Nenhuma coluna da fonte é descartada. Os nomes seguem o contrato (`Data` vira `data_expectativa`, `baseCalculo`, `codigo_base_calculo`, `numeroRespondentes`, `quantidade_respondentes`); a fonte escreve alguns nomes com maiúscula inicial e outros em minúsculas conforme o conjunto e o ano, e o casamento ignora a caixa.
- `data_expectativa` é data; `media`, `mediana`, `desvio_padrao`, `minimo` e `maximo` são ponto flutuante de 64 bits; `quantidade_respondentes` é inteiro de 32 bits; `codigo_base_calculo` é texto (`0` ou `1`, um código e não uma contagem); `trimestre_projetado` fica texto `T/AAAA` (por exemplo `1/2026`), sem formato de data para trimestre; o resto, texto.
- Os valores `media`, `mediana`, `minimo` e `maximo` chegam como estão: o conversor não filtra nem arredonda.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `data` → `data_expectativa`, `numero_respondentes` → `quantidade_respondentes`, `base_calculo` → `codigo_base_calculo`, `data_referencia` → `trimestre_projetado`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **A unidade depende do indicador.** `media`, `mediana`, `desvio_padrao`, `minimo` e `maximo` estão em unidades que mudam com o indicador (por exemplo, % para inflação, PIB, desocupação e Selic; R$/US$ para o câmbio; US$ bilhões para balança comercial, conta corrente e investimento direto; % do PIB para dívidas e resultados fiscais, segundo o relatório Focus: a API não traz a unidade). Compare só valores do mesmo `indicador` (e, nos anuais, do mesmo `indicador_detalhe`).
- **`codigo_base_calculo` quase duplica as linhas e faz parte da chave.** Desde 2021-03-31 cada estatística sai duas vezes na mesma data, uma com `codigo_base_calculo` = 0 (expectativas dos últimos 30 dias) e outra com 1 (dos últimos 4 dias úteis). Somar ou contar as linhas sem escolher a base conta tudo em dobro. Use sempre um filtro explícito de `codigo_base_calculo` (conferido em 2026-12-09 nos dados de 32.340 linhas de 2026, 231 datas).
- **Duas datas por linha.** `data_expectativa` é o dia do cálculo; `trimestre_projetado` é o período projetado, que pode estar anos à frente do dia. Para a série de um mesmo período de referência ao longo do tempo, filtre `trimestre_projetado`; para a curva de um dia, filtre `data_expectativa`.
- **Revisões retroativas.** O fetcher rebaixa a cada execução os 14 dias que antecedem a última data guardada e troca essas linhas no bruto, para pegar revisões; a fonte não informa quando revisa (não há `ETag` nem `Last-Modified`), e as revisões antigas fora da janela só entram com uma carga completa (`sync --force`).

## Exemplos

Mediana das expectativas de PIB total por trimestre de referência, no último dia, com a base de 4 dias úteis:

```python
import polars as pl

df = pl.scan_parquet(
    "lake/bcb-microdados/expectativas-trimestrais/**/*.parquet", hive_partitioning=True
)
ultimo = df.select(pl.col("data_expectativa").max()).collect().item()
pib = (
    df.filter(
        (pl.col("data_expectativa") == ultimo)
        & (pl.col("indicador") == "PIB Total")
        & (pl.col("codigo_base_calculo") == "1")
    )
    .select("trimestre_projetado", "mediana")
    .collect()
)
```

## Referências

- Conjunto "Expectativas de Mercado" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
- Especificação do serviço Olinda `Expectativas` v1 (Swagger): https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/swagger-ui3#/
- Relatório Focus (BCB): https://www.bcb.gov.br/publicacoes/focus
- Consulta das séries estatísticas do Focus (BCB): https://www3.bcb.gov.br/expectativas2/#/consultaSeriesEstatisticas
