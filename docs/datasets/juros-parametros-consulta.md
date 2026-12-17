---
dataset:
  id: juros-parametros-consulta
  fonte: bcb-microdados
  titulo: "Taxas de juros: segmentos e modalidades"
  resumo: Combinações de segmento e modalidade de crédito disponíveis na consulta de taxas de juros, com o tipo (diária ou mensal).
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: atualizada quando o BCB muda as modalidades
  cobertura: {inicio: 2012-01, fim: em-curso}
  unidade: uma combinação de segmento e modalidade de crédito
  granularidade: {espacial: não se aplica, temporal: não se aplica}
  formato_bruto: JSON da API OData Olinda (taxaJuros v2, conjunto de entidades ParametrosConsulta), um arquivo só
  lake: {estado: convertido, particoes: [], chave: [codigo_segmento, codigo_modalidade], colunas: 5}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-09
  versao_fetcher: 0.8.0
---

# Taxas de juros: segmentos e modalidades

## Resumo

Lista das combinações de segmento (pessoa física ou jurídica) e modalidade de crédito da consulta de taxas de juros do BCB, com o tipo da modalidade (diária ou mensal). Dimensão de `juros-diaria`.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/juros-parametros-consulta` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto taxas-de-juros-de-operacoes-de-credito no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | atualizada quando o BCB muda as modalidades |
| Cobertura | 2012-01 a em-curso |
| Unidade (uma linha) | uma combinação de segmento e modalidade de crédito |
| Granularidade | espacial: não se aplica; temporal: não se aplica |
| Formato bruto | JSON da API OData Olinda (taxaJuros v2, conjunto de entidades ParametrosConsulta), um arquivo só |
| Estado no lake | convertido |
| Partições | — |
| Chave | `codigo_segmento`, `codigo_modalidade` |
| Colunas | 5 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-09 |
| Versão do fetcher | 0.8.0 |

## Origem e coleta

- O fetcher consulta o serviço Olinda `taxaJuros` v2 (`https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/odata/`), com 1 requisição por segundo ao host e pausa do host inteiro depois de um 429. A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`.
- Consulta o conjunto de entidades `ParametrosConsulta` numa única requisição (29 linhas em 2026-12-09; a resposta chegou a levar 12 segundos). No bruto é `juros-parametros-consulta/juros-parametros-consulta@<AAAAMMDD>.json`, com o sidecar `.manifest.json`; uma versão nova só é gravada quando o conteúdo muda.

## Conteúdo

- 29 combinações em 2026-12-09: 23 modalidades diárias (`D`) e 6 mensais (`M`); as mensais são todas de pessoa física (`codigoSegmento` 1).
- Dá o nome das modalidades que `juros-diaria` traz por código (`codigo_modalidade`). A lista é a vigente: a cobertura de 2012-01 em diante é a das janelas a que ela se aplica, não a de uma série própria.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_segmento` | `codigoSegmento` | texto | Código do segmento de clientes (por exemplo 1 para pessoa física e 2 para pessoa jurídica), como a fonte publica. | — | — |
| `nome_segmento` | `Segmento` / `segmento` | texto | Nome do segmento de clientes (Pessoa Física, Pessoa Jurídica). | — | — |
| `codigo_modalidade` | `codigoModalidade` | texto | Código da modalidade de crédito, como a fonte publica (texto numérico). | — | — |
| `nome_modalidade` | `Modalidade` / `modalidade` | texto | Nome da modalidade de crédito, incluindo o indexador (por exemplo Financiamento imobiliário com taxas de mercado - Prefixado). | — | — |
| `tipo_modalidade` | `tipoModalidade` | texto | Periodicidade da modalidade na consulta: D (taxas diárias, por semana de coleta) ou M (taxas mensais), como a fonte publica. | — | — |

## No lake

- Dataset `bcb-microdados/juros-parametros-consulta`, sem partição (dimensão): um Parquet só, regravado quando o bruto muda.
- O Parquet é tipado pelo contrato de colunas `contratos/juros-parametros-consulta.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Nenhuma coluna é descartada; todas ficam texto (os códigos são texto).
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `segmento` → `nome_segmento`, `modalidade` → `nome_modalidade`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Há nomes repetidos.** Em 2026-12-09 `Cheque especial - Prefixado` e `Desconto de cheques - Prefixado` aparecem duas vezes (uma por segmento, com códigos diferentes): o nome não identifica a modalidade, o par `codigo_segmento` e `codigo_modalidade` sim.
- **Os códigos de modalidade têm 6 ou 7 dígitos.** Mantenha como texto, para não perder o zero à esquerda se houver.
- **Muda pouco.** É a lista vigente: uma modalidade descontinuada pode sumir daqui e continuar em `juros-diaria` nos anos antigos.

## Exemplos

Modalidades diárias de pessoa física, com o código que `juros-diaria` usa:

```python
import polars as pl

df = pl.read_parquet("lake/bcb-microdados/juros-parametros-consulta/*.parquet")
pf = df.filter((pl.col("codigo_segmento") == "1") & (pl.col("tipo_modalidade") == "D"))
```

## Referências

- Conjunto "Taxas de juros de operações de crédito por instituição financeira" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/taxas-de-juros-de-operacoes-de-credito
- Especificação do serviço Olinda `taxaJuros` v2 (Swagger): https://olinda.bcb.gov.br/olinda/servico/taxaJuros/versao/v2/swagger-ui3#/
- Taxas de juros (BCB): https://www.bcb.gov.br/estatisticas/taxasjuros
