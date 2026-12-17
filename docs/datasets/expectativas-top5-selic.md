---
dataset:
  id: expectativas-top5-selic
  fonte: bcb-microdados
  titulo: "Focus Top 5: expectativas da Selic por reunião"
  resumo: Estatísticas diárias das expectativas do grupo Top 5 de instituições para a Selic por reunião do Copom, por horizonte (curto, médio e longo prazo).
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: diária, nos dias úteis; o relatório Focus sai às segundas-feiras
  cobertura: {inicio: 2004-11, fim: em-curso}
  unidade: uma estatística do Top 5 da Selic para uma reunião do Copom, calculada em uma data, de um tipo de cálculo
  granularidade: {espacial: Brasil, temporal: dia útil de cálculo}
  formato_bruto: JSON da API OData Olinda (Expectativas v1, conjunto de entidades ExpectativasMercadoTop5Selic), um arquivo por ano da data de cálculo
  lake: {estado: convertido, particoes: [ano], chave: [ano, data_expectativa, indicador, reuniao, tipo_calculo], colunas: 10}
  unidades_de_medida:
    media: varia com o indicador (ver Cuidados de uso)
    mediana: varia com o indicador (ver Cuidados de uso)
    desvio_padrao: varia com o indicador (ver Cuidados de uso)
    minimo: varia com o indicador (ver Cuidados de uso)
    maximo: varia com o indicador (ver Cuidados de uso)
    coeficiente_variacao: razão
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Focus Top 5: expectativas da Selic por reunião

## Resumo

Estatísticas diárias das expectativas do grupo Top 5 de instituições para a Selic por reunião do Copom, por horizonte (curto, médio e longo prazo). É um dos 13 conjuntos de entidades do serviço `Expectativas` do Olinda; o conjunto completo do Focus está nos datasets `expectativas-*` da fonte (ver o [README da fonte](../README.md)).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/expectativas-top5-selic` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | diária, nos dias úteis; o relatório Focus sai às segundas-feiras |
| Cobertura | 2004-11 a em-curso |
| Unidade (uma linha) | uma estatística do Top 5 da Selic para uma reunião do Copom, calculada em uma data, de um tipo de cálculo |
| Granularidade | espacial: Brasil; temporal: dia útil de cálculo |
| Formato bruto | JSON da API OData Olinda (Expectativas v1, conjunto de entidades ExpectativasMercadoTop5Selic), um arquivo por ano da data de cálculo |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `data_expectativa`, `indicador`, `reuniao`, `tipo_calculo` |
| Colunas | 10 |
| Unidades de medida | `media`: varia com o indicador (ver Cuidados de uso); `mediana`: varia com o indicador (ver Cuidados de uso); `desvio_padrao`: varia com o indicador (ver Cuidados de uso); `minimo`: varia com o indicador (ver Cuidados de uso); `maximo`: varia com o indicador (ver Cuidados de uso); `coeficiente_variacao`: razão |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `ExpectativasMercadoTop5Selic` do serviço Olinda `Expectativas` v1 (`https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoTop5Selic`), um ano da `Data` por arquivo, em páginas de 20 mil linhas e por intervalo de chave: `$filter=Data ge '<início da janela>' and Data le '<AAAA>-12-31'` ordenado por `Data` e pela chave natural (`indicador, reuniao, tipo_calculo`), nunca por `$skip` (a API fica muito lenta em deslocamentos altos: uma página final levou mais de 8 minutos). A latência de cada requisição varia de décimos de segundo a alguns segundos (de 5 a 10 s até em `$top=1` na sondagem de 2026-10); o fetcher espaça as requisições em 1 s e pausa o host inteiro depois de um 429.
- A API não responde a `HEAD` (403) nem a `/$count` e não manda `ETag` nem `Last-Modified`; por isso o frescor sai do arquivo local: anos fechados há mais de 14 dias e verificados depois disso ficam congelados, e o ano corrente é verificado uma vez por dia.
- O sync é incremental: a cada execução baixa só a janela dos 14 dias antes da última data guardada (nos anos novos, o ano inteiro) e troca no arquivo as linhas dessa janela. O arquivo só ganha versão nova se o conteúdo mudou; sem mudança, o arquivo vigente e o hash do bruto ficam iguais e o lake não reconverte.
- No bruto, cada ano é `expectativas-top5-selic/expectativas-top5-selic_<AAAA>@<AAAAMMDD>.json` (`{"value": [...]}`, uma linha por linha, ordenado por data e chave), com o sidecar `.manifest.json` do ano. O carimbo `@AAAAMMDD` é o dia da coleta que mudou o conteúdo: sem mudança o arquivo vigente fica como está, e uma revisão da fonte grava uma versão nova do ano, sem apagar a anterior; o lake lê a mais recente. O conjunto de entidades `ExpectativasMercadoInstituicoes` existe só como tipo no `$metadata` (devolve 400 como conjunto): não há microdado por instituição.

## Conteúdo

- Uma estatística do Top 5 da Selic para uma reunião do Copom, calculada em uma data, de um tipo de cálculo. Cerca de 181 mil linhas em 2026-10 (181.206), desde 2004-11.
- Em 2026, até 2026-12-04, o ano tem 7.378 linhas em 231 datas de cálculo (conferido em 2026-12-09).
- Indicadores: `Selic`.
- `reuniao`: `R<n>/<ano>` (por exemplo `R7/2028`), as reuniões do Copom de cada ano; até oito por ano.

## Variáveis

As descrições vêm da especificação Swagger do serviço Olinda `Expectativas` v1.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `indicador` | `Indicador` | texto | Indicador macroeconômico pesquisado (IPCA, PIB Total, Câmbio, Selic e outros), como a fonte publica. | — | 2004 a 2026 |
| `data_expectativa` | `Data` | data | Dia útil em que a estatística das expectativas foi calculada (campo Data da fonte). Coincide com a partição ano. | — | 2004 a 2026 |
| `reuniao` | `Reuniao` | texto | Reunião do Copom para a qual a estatística é esperada, no texto da fonte R<número>/<ano> (por exemplo R1/2026). | — | 2004 a 2026 |
| `tipo_calculo` | `tipoCalculo` | texto | Tipo de cálculo do ranking Top 5 (os cinco melhores previsores), por horizonte da projeção: C (curto prazo), M (médio prazo) ou L (longo prazo). | — | 2004 a 2026 |
| `media` | `Media` | número | Média das expectativas das instituições credenciadas. A unidade depende do indicador. | — | 2004 a 2026 |
| `mediana` | `Mediana` | número | Mediana das expectativas. A unidade depende do indicador. | — | 2004 a 2026 |
| `desvio_padrao` | `DesvioPadrao` | número | Desvio padrão das expectativas. A unidade depende do indicador. | — | 2004 a 2026 |
| `coeficiente_variacao` | `CoeficienteVariacao` | número | Coeficiente de variação das expectativas (desvio padrão sobre a média). Só o conjunto top5 da Selic o traz. | — | 2004 a 2026 |
| `minimo` | `Minimo` | número | Menor expectativa informada. A unidade depende do indicador. | — | 2004 a 2026 |
| `maximo` | `Maximo` | número | Maior expectativa informada. A unidade depende do indicador. | — | 2004 a 2026 |

## No lake

- Dataset `bcb-microdados/expectativas-top5-selic`, particionado por `ano` (o ano de `Data`); um Parquet por ano do bruto.
- O Parquet é tipado pelo contrato de colunas `contratos/expectativas-top5-selic.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Nenhuma coluna da fonte é descartada. Os nomes seguem o contrato (`Data` vira `data_expectativa`, `baseCalculo`, `codigo_base_calculo`, `numeroRespondentes`, `quantidade_respondentes`); a fonte escreve alguns nomes com maiúscula inicial e outros em minúsculas conforme o conjunto e o ano, e o casamento ignora a caixa.
- `data_expectativa` é data; `media`, `mediana`, `desvio_padrao`, `coeficiente_variacao`, `minimo` e `maximo` são ponto flutuante de 64 bits; `reuniao` fica texto `R<n>/<ano>`; `tipo_calculo` é texto; o resto, texto.
- Os valores `media`, `mediana`, `minimo` e `maximo` chegam como estão: o conversor não filtra nem arredonda.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `data` → `data_expectativa`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **A unidade depende do indicador.** `media`, `mediana`, `desvio_padrao`, `minimo` e `maximo` estão em unidades que mudam com o indicador (por exemplo, % para inflação, PIB, desocupação e Selic; R$/US$ para o câmbio; US$ bilhões para balança comercial, conta corrente e investimento direto; % do PIB para dívidas e resultados fiscais, segundo o relatório Focus: a API não traz a unidade). Compare só valores do mesmo `indicador` (e, nos anuais, do mesmo `indicador_detalhe`).
- **O Top 5 não é o conjunto inteiro de respondentes.** A própria fonte fala em "rankings Top 5" e em "datas de referência dos rankings" (ver `expectativas-datas-referencia`): as estatísticas são as de um grupo de cinco instituições escolhido por ranking, por horizonte (`tipo_calculo`: curto, médio e longo prazo), segundo a metodologia do BCB, que a API não repete. Não as compare com as do conjunto completo sem filtrar a mesma data e o mesmo período; o dado não diz quem são as instituições (a fonte não publica o microdado por instituição).
- **Nomes de coluna em minúsculas na fonte.** Neste conjunto a API devolve `indicador`, `reuniao`, `media`, `mediana`, `desvioPadrao`, `minimo` e `maximo` em minúsculas; no lake todos seguem o mesmo `snake_case` dos demais conjuntos (`desvio_padrao`).
- **Há estatísticas vazias.** Em partes do histórico antigo o desvio padrão, o mínimo e o máximo vêm nulos (por exemplo, todas as linhas do Top 5 mensal de 2001-11 a 2001-12 não têm `desvio_padrao` nas amostras conferidas); a fonte não informa a causa.
- **Duas datas por linha.** `data_expectativa` é o dia do cálculo; `reuniao` é o período projetado, que pode estar anos à frente do dia. Para a série de um mesmo período de referência ao longo do tempo, filtre `reuniao`; para a curva de um dia, filtre `data_expectativa`.
- **Revisões retroativas.** O fetcher rebaixa a cada execução os 14 dias que antecedem a última data guardada e troca essas linhas no bruto, para pegar revisões; a fonte não informa quando revisa (não há `ETag` nem `Last-Modified`), e as revisões antigas fora da janela só entram com uma carga completa (`sync --force`).

## Exemplos

Selic esperada (mediana) pelo Top 5 de curto prazo por reunião, no último dia:

```python
import polars as pl

df = pl.scan_parquet(
    "lake/bcb-microdados/expectativas-top5-selic/**/*.parquet", hive_partitioning=True
)
ultimo = df.select(pl.col("data_expectativa").max()).collect().item()
curva = (
    df.filter((pl.col("data_expectativa") == ultimo) & (pl.col("tipo_calculo") == "C"))
    .select("reuniao", "mediana", "coeficiente_variacao")
    .collect()
)
```

## Referências

- Conjunto "Expectativas de Mercado" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
- Especificação do serviço Olinda `Expectativas` v1 (Swagger): https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/swagger-ui3#/
- Relatório Focus (BCB): https://www.bcb.gov.br/publicacoes/focus
- Consulta das séries estatísticas do Focus (BCB): https://www3.bcb.gov.br/expectativas2/#/consultaSeriesEstatisticas
