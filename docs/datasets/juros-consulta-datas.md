---
dataset:
  id: juros-consulta-datas
  fonte: bcb-microdados
  titulo: "Taxas de juros: períodos de consulta"
  resumo: Janelas de datas disponíveis para a consulta de taxas de juros, diárias e mensais.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: diária, nos dias úteis
  cobertura: {inicio: 2012-01, fim: em-curso}
  unidade: uma janela de datas (início e fim) de uma modalidade diária ou mensal
  granularidade: {espacial: não se aplica, temporal: janela}
  formato_bruto: JSON da API OData Olinda (taxaJuros v2, conjunto de entidades ConsultaDatas), um arquivo só
  lake: {estado: convertido, particoes: [], chave: [data_inicio_periodo, data_fim_periodo, tipo_modalidade], colunas: 3}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Taxas de juros: períodos de consulta

## Resumo

Lista das janelas de datas (início e fim) da consulta de taxas de juros do BCB, nas modalidades diárias e mensais. Dimensão de `juros-diaria`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/juros-consulta-datas` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | diária, nos dias úteis |
| Cobertura | 2012-01 a em-curso |
| Unidade (uma linha) | uma janela de datas (início e fim) de uma modalidade diária ou mensal |
| Granularidade | espacial: não se aplica; temporal: janela |
| Formato bruto | JSON da API OData Olinda (taxaJuros v2, conjunto de entidades ConsultaDatas), um arquivo só |
| Estado no lake | convertido |
| Partições | — |
| Chave | `data_inicio_periodo`, `data_fim_periodo`, `tipo_modalidade` |
| Colunas | 3 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o serviço Olinda `taxaJuros` v2 (`https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata/`), com 1 requisição por segundo ao host e pausa do host inteiro depois de um 429. A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`.
- Consulta o conjunto de entidades `ConsultaDatas` numa única requisição (3.912 linhas em 2026-12-09), sem filtro nem paginação. No bruto é `juros-consulta-datas/juros-consulta-datas@<AAAAMMDD>.json`, com o sidecar `.manifest.json`; uma versão nova só é gravada quando o conteúdo muda, e a verificação é feita uma vez por dia.

## Conteúdo

- 3.912 janelas em 2026-12-09: 3.734 diárias (`D`, de 2012-01-02 a 2026-11-17) e 178 mensais (`M`, de 2012-01-01 a 2026-10-01).
- É o catálogo das janelas de `juros-diaria` (e de `juros-mensal`): cada `data_inicio_periodo` e `data_fim_periodo` daqui corresponde a uma janela dos rankings.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_inicio_periodo` | `InicioPeriodo` / `inicioPeriodo` | data | Primeiro dia do período da consulta (a semana de coleta das taxas médias). | — | — |
| `data_fim_periodo` | `FimPeriodo` / `fimPeriodo` | data | Último dia do período da consulta. | — | — |
| `tipo_modalidade` | `tipoModalidade` | texto | Periodicidade da modalidade na consulta: D (taxas diárias, por semana de coleta) ou M (taxas mensais), como a fonte publica. | — | — |

## No lake

- Dataset `bcb-microdados/juros-consulta-datas`, sem partição (dimensão): um Parquet só, regravado quando o bruto muda.
- O Parquet é tipado pelo contrato de colunas `contratos/juros-consulta-datas.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- As duas datas viram data; `tipo_modalidade` fica texto. Nenhuma coluna é descartada.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `inicio_periodo` → `data_inicio_periodo`, `fim_periodo` → `data_fim_periodo`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Catálogo de janelas, não de taxas.** Uma janela listada aqui pode ainda não ter taxas no ranking; o contrário (taxa sem janela) não se espera.
- **Cresce a cada dia útil.** A tabela inteira é baixada a cada verificação (uma requisição de poucos segundos).
- **A janela diária não é a data de publicação.** `data_inicio_periodo` é o primeiro dia útil da janela de 5 dias úteis, não o dia em que o BCB publicou.

## Exemplos

Janelas diárias de 2026 (o número de rankings do ano):

```python
import polars as pl

df = pl.read_parquet("lake/bcb-microdados/juros-consulta-datas/*.parquet")
janelas = df.filter(
    (pl.col("tipo_modalidade") == "D")
    & (pl.col("data_inicio_periodo").dt.year() == 2026)
).height
```

## Referências

- Conjunto "Taxas de juros de operações de crédito por instituição financeira" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
- Especificação do serviço Olinda `taxaJuros` v2 (Swagger): https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/swagger-ui3#/
- Taxas de juros (BCB): https://www.bcb.gov.br/estatisticas/taxasjuros
