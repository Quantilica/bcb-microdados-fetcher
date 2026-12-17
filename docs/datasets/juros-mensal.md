---
dataset:
  id: juros-mensal
  fonte: bcb-microdados
  titulo: "Taxas de juros: ranking mensal por instituição"
  resumo: Taxa média de juros por instituição financeira e mês, nas modalidades de financiamento imobiliário, com a posição da instituição no ranking.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: mensal
  cobertura: {inicio: 2012-01, fim: em-curso}
  unidade: uma instituição financeira em uma modalidade em um mês, com a taxa e a posição no ranking
  granularidade: {espacial: instituição financeira, temporal: mês}
  formato_bruto: JSON da API OData Olinda (taxaJuros v2, conjunto de entidades TaxasJurosMensalPorMes), um arquivo por ano
  lake: {estado: convertido, particoes: [ano], chave: [ano, competencia, nome_modalidade, posicao], colunas: 8}
  unidades_de_medida:
    posicao: posição no ranking
    percentual_juros_ao_mes: "% ao mês"
    percentual_juros_ao_ano: "% ao ano"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Taxas de juros: ranking mensal por instituição

## Resumo

Taxas médias de juros por instituição financeira para as modalidades de financiamento imobiliário, para as quais o BCB divulga só a média mensal, com a posição da instituição no ranking de taxas. As demais modalidades têm taxa diária, em `juros-diaria`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/juros-mensal` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal |
| Cobertura | 2012-01 a em-curso |
| Unidade (uma linha) | uma instituição financeira em uma modalidade em um mês, com a taxa e a posição no ranking |
| Granularidade | espacial: instituição financeira; temporal: mês |
| Formato bruto | JSON da API OData Olinda (taxaJuros v2, conjunto de entidades TaxasJurosMensalPorMes), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `competencia`, `nome_modalidade`, `posicao` |
| Colunas | 8 |
| Unidades de medida | `posicao`: posição no ranking; `percentual_juros_ao_mes`: % ao mês; `percentual_juros_ao_ano`: % ao ano |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o serviço Olinda `taxaJuros` v2 (`https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata/`), com 1 requisição por segundo ao host e pausa do host inteiro depois de um 429. A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`.
- Consulta o conjunto de entidades `TaxasJurosMensalPorMes` por intervalo de `anoMes` (`anoMes ge '<AAAA>-01' and anoMes le '<AAAA>-12'`, ordenado por `anoMes` e pela chave natural), nunca por `$skip`. O conjunto é pequeno (em 2026, 382 linhas), então o ano corrente é rebaixado inteiro a cada verificação e os anos fechados há mais de uma verificação ficam congelados.
- No bruto, cada ano é `juros-mensal/juros-mensal_<AAAA>@<AAAAMMDD>.json` (`{"value": [...]}`), com o sidecar `.manifest.json`. O carimbo `@AAAAMMDD` é o dia da coleta que mudou o conteúdo: sem mudança o arquivo vigente fica como está, e uma revisão da fonte grava uma versão nova do ano, sem apagar a anterior; o lake lê a mais recente.

## Conteúdo

- Uma linha por instituição, modalidade e mês. Em 2026-10 a fonte somava cerca de 6 mil linhas (5.956, de 2012-01 a 2026-09); em 2026-12-09, 2012 tem 384 linhas e 2026 tem 382, de 2026-01 a 2026-10 (o último mês fechado).
- As seis modalidades de financiamento imobiliário, nas combinações entre taxas de mercado ou reguladas e indexadores (prefixado, TR, IPCA): `Financiamento imobiliário com taxas de mercado - Prefixado`, `... - Pós-fixado referenciado em TR`, `... - Pós-fixado referenciado em IPCA`, e as três equivalentes com taxas reguladas. Em 2012-01 há 33 linhas; as modalidades indexadas ao IPCA entram depois.
- O BCB só publica taxa **mensal** para essas modalidades; as demais têm taxa diária (ver `juros-diaria`).

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_mes` | `Mes` | data | Mês da taxa, escrito pela fonte como MMM-AAAA (Jan-2026) e gravado como primeiro dia do mês. É o mesmo mês de competencia. | — | 2012 a 2026 |
| `nome_modalidade` | `Modalidade` / `modalidade` | texto | Nome da modalidade de crédito, incluindo o indexador (por exemplo Financiamento imobiliário com taxas de mercado - Prefixado). | — | 2012 a 2026 |
| `posicao` | `Posicao` | inteiro | Posição da instituição no ranking de taxas da modalidade (1 é a menor taxa). | — | 2012 a 2026 |
| `nome_instituicao_financeira` | `InstituicaoFinanceira` | texto | Nome da instituição financeira, como a fonte publica. | — | 2012 a 2026 |
| `percentual_juros_ao_mes` | `TaxaJurosAoMes` | número | Taxa média de juros ao mês da instituição na modalidade e no período. | % ao mês | 2012 a 2026 |
| `percentual_juros_ao_ano` | `TaxaJurosAoAno` | número | Taxa média de juros ao ano da instituição na modalidade e no período. | % ao ano | 2012 a 2026 |
| `cnpj_basico` | `cnpj8` | texto | CNPJ básico (8 primeiros dígitos) da instituição financeira, com zeros à esquerda. | — | 2012 a 2026 |
| `competencia` | `anoMes` | data | Mês da taxa, como primeiro dia do mês; a fonte o escreve AAAA-MM. Coincide com a partição ano. | — | 2012 a 2026 |

## No lake

- Dataset `bcb-microdados/juros-mensal`, particionado por `ano` (o ano de `anoMes`); um Parquet por ano do bruto.
- O Parquet é tipado pelo contrato de colunas `contratos/juros-mensal.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Nenhuma coluna da fonte é descartada. `competencia` (`anoMes`, `AAAA-MM`) e `data_mes` (`Mes`, `MMM-AAAA`) são datas do primeiro dia do mês e dizem o mesmo mês; `percentual_juros_ao_mes` e `percentual_juros_ao_ano`, ponto flutuante de 64 bits, em %; `posicao`, inteiro de 32 bits; `cnpj_basico`, texto (preserva zeros à esquerda).
- O ano do arquivo é o de todas as linhas; arquivo com linha de outro ano é erro do arquivo.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `modalidade` → `nome_modalidade`, `instituicao_financeira` → `nome_instituicao_financeira`, `taxa_juros_ao_mes` → `percentual_juros_ao_mes`, `taxa_juros_ao_ano` → `percentual_juros_ao_ano`, `cnpj8` → `cnpj_basico`, `mes` → `data_mes`, `ano_mes` → `competencia`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Ranking, não média de mercado.** Cada linha é uma instituição; a taxa média do mercado numa modalidade não é a média simples das linhas (o BCB pondera pelos valores contratados na publicação oficial, e a API não traz os valores contratados).
- **Mesmos números em `juros-diaria`.** A consulta unificada do BCB (`juros-diaria`) também traz estas seis modalidades, com janela de um mês civil; em 2026-01 as 38 linhas dos dois datasets têm a mesma taxa e o mesmo `cnpj_basico` (conferido em 2026-12-09). Não some os dois datasets.
- **A chave é `competencia`, `nome_modalidade` e `posicao`.** A mesma instituição aparece numa linha por modalidade e mês.
- **Mês corrente.** O último mês publicado é o fechado; a série não traz o mês em curso.

## Exemplos

Menor taxa ao ano por modalidade no último mês publicado:

```python
import polars as pl

df = pl.scan_parquet(
    "lake/bcb-microdados/juros-mensal/**/*.parquet", hive_partitioning=True
)
ultimo = df.select(pl.col("competencia").max()).collect().item()
melhores = (
    df.filter((pl.col("competencia") == ultimo) & (pl.col("posicao") == 1))
    .select("nome_modalidade", "nome_instituicao_financeira", "percentual_juros_ao_ano")
    .collect()
)
```

## Referências

- Conjunto "Taxas de juros de operações de crédito por instituição financeira" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
- Especificação do serviço Olinda `taxaJuros` v2 (Swagger): https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/swagger-ui3#/
- Taxas de juros (BCB): https://www.bcb.gov.br/estatisticas/taxasjuros
