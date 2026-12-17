---
dataset:
  id: expectativas-datas-referencia
  fonte: bcb-microdados
  titulo: "Focus: datas de referência dos rankings Top 5"
  resumo: Para cada indicador e período, as duas datas de referência dos rankings Top 5 do Focus.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: atualizada junto com o Focus
  cobertura: {inicio: 2001-11, fim: em-curso}
  unidade: um indicador em um período (mês de referência ou reunião do Copom), com as duas datas de referência do ranking Top 5
  granularidade: {espacial: Brasil, temporal: mês de referência ou reunião}
  formato_bruto: JSON da API OData Olinda (Expectativas v1, conjunto de entidades DatasReferencia), um arquivo só
  lake: {estado: convertido, particoes: [], chave: [indicador, periodo], colunas: 4}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Focus: datas de referência dos rankings Top 5

## Resumo

Tabela de apoio do Focus: para cada indicador e período (mês de referência ou reunião do Copom), as duas datas de referência dos rankings Top 5. Complementa os conjuntos `expectativas-top5-*`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/expectativas-datas-referencia` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto expectativas-mercado no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | atualizada junto com o Focus |
| Cobertura | 2001-11 a em-curso |
| Unidade (uma linha) | um indicador em um período (mês de referência ou reunião do Copom), com as duas datas de referência do ranking Top 5 |
| Granularidade | espacial: Brasil; temporal: mês de referência ou reunião |
| Formato bruto | JSON da API OData Olinda (Expectativas v1, conjunto de entidades DatasReferencia), um arquivo só |
| Estado no lake | convertido |
| Partições | — |
| Chave | `indicador`, `periodo` |
| Colunas | 4 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `DatasReferencia` do serviço Olinda `Expectativas` v1 numa única requisição (a tabela é pequena: 1.191 linhas em 2026-12-09), sem filtro nem paginação. A API não responde a `HEAD` e não manda `ETag`.
- No bruto é `expectativas-datas-referencia/expectativas-datas-referencia@<AAAAMMDD>.json`, com o sidecar `.manifest.json`; uma versão nova só é gravada quando o conteúdo muda, e a verificação é feita uma vez por dia.
- É a dimensão dos conjuntos do Top 5: diz quais são as duas datas de referência dos rankings de cada indicador e período.

## Conteúdo

- Uma linha por indicador e período: 1.191 linhas em 2026-12-09, com 11 indicadores (`Câmbio`, `IGP-DI`, `IGP-M`, `INPC`, `IPA-DI`, `IPA-M`, `IPCA`, `IPCA Administrados`, `PIB Total`, `Selic`, `Taxa de desocupação`), do período `11/2001` à reunião `R8/2027`.
- `periodo` é um mês (`MM/AAAA`) ou, na Selic, uma reunião do Copom (`R<n>/<ano>`).

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `indicador` | `Indicador` | texto | Indicador macroeconômico pesquisado, como a fonte publica. | — | — |
| `periodo` | `periodo` | texto | Período de referência no texto da fonte (por exemplo 11/2001, mês e ano). | — | — |
| `data_referencia_1` | `DataReferencia1` | data | Primeira data de referência do período, como a fonte publica. | — | — |
| `data_referencia_2` | `DataReferencia2` | data | Segunda data de referência do período, como a fonte publica. | — | — |

## No lake

- Dataset `bcb-microdados/expectativas-datas-referencia`, sem partição (dimensão): um Parquet só, regravado quando o bruto muda.
- O Parquet é tipado pelo contrato de colunas `contratos/expectativas-datas-referencia.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- `data_referencia_1` e `data_referencia_2` são datas; `indicador` e `periodo` ficam texto. Nenhuma coluna é descartada (conferido em 2026-12-09: 1.191 linhas no bruto e no lake).
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `data_referencia1` → `data_referencia_1`, `data_referencia2` → `data_referencia_2`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Sem `Data` e sem partição.** É uma tabela de apoio, não uma série: o fetcher a baixa inteira a cada verificação, e o lake guarda a versão mais recente.
- **A fonte não explica o que as duas datas marcam.** O Swagger diz só "Primeira data de referência" e "Segunda data de referência" para os rankings Top 5 do período; o significado exato depende da metodologia do BCB, não repetida na API.
- **Os períodos futuros já constam.** A tabela vai até `R8/2027` (conferido em 2026-12-09), antes de haver estatística para esses períodos.

## Exemplos

Datas de referência do Top 5 para o IPCA nos meses de 2026:

```python
import polars as pl

df = pl.read_parquet("lake/bcb-microdados/expectativas-datas-referencia/*.parquet")
ipca = df.filter(
    (pl.col("indicador") == "IPCA") & pl.col("periodo").str.ends_with("/2026")
).sort(pl.col("periodo").str.slice(3, 4), pl.col("periodo").str.slice(0, 2))
```

## Referências

- Conjunto "Expectativas de Mercado" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/expectativas-mercado
- Especificação do serviço Olinda `Expectativas` v1 (Swagger): https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/swagger-ui3#/
