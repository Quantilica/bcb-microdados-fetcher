---
dataset:
  id: pagamentos-estabelecimentos-credenciados
  fonte: bcb-microdados
  titulo: "Meios de pagamento: estabelecimentos credenciados por bandeira"
  resumo: "Estabelecimentos credenciados e ativos por trimestre, bandeira e função do cartão."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 1999-01, fim: em-curso}
  unidade: "um trimestre por bandeira e função"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função EstabCredTransDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_bandeira, nome_funcao_cartao], colunas: 5}
  unidades_de_medida:
    quantidade_estabelecimentos_credenciados: "estabelecimentos"
    quantidade_estabelecimentos_ativos: "estabelecimentos"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: estabelecimentos credenciados por bandeira

## Resumo

Estabelecimentos credenciados e ativos por trimestre, bandeira e função do cartão.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-estabelecimentos-credenciados` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 1999-01 a em-curso |
| Unidade (uma linha) | um trimestre por bandeira e função |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função EstabCredTransDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_bandeira`, `nome_funcao_cartao` |
| Colunas | 5 |
| Unidades de medida | `quantidade_estabelecimentos_credenciados`: estabelecimentos; `quantidade_estabelecimentos_ativos`: estabelecimentos |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `EstabCredTransDA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_EstabCredTransDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-estabelecimentos-credenciados/pagamentos-estabelecimentos-credenciados_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 1.466 linhas em 28 arquivo(s) anual(is) (1999 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, bandeira e função, de 1999-T1 em diante.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_bandeira` | `bandeira` | texto | Bandeira do cartão, como a fonte publica. | — | — |
| `nome_funcao_cartao` | `funcaoCartao` | texto | Função do cartão: Crédito, Débito ou Pré-pago. | — | — |
| `quantidade_estabelecimentos_credenciados` | `qtdEstabCredenciados` | inteiro | Estabelecimentos credenciados para aceitar a bandeira e a função no trimestre. | estabelecimentos | — |
| `quantidade_estabelecimentos_ativos` | `qtdEstabAtivos` | inteiro | Estabelecimentos que transacionaram no trimestre. | estabelecimentos | — |

## No lake

- Dataset `bcb-microdados/pagamentos-estabelecimentos-credenciados`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-estabelecimentos-credenciados.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Estabelecimento credenciado em mais de uma bandeira conta em cada uma.** Não some bandeiras para obter o número de estabelecimentos; para isso use `pagamentos-estabelecimentos-uf`.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

e = pl.read_parquet(
    "lake/bcb-microdados/pagamentos-estabelecimentos-credenciados/**/*.parquet"
)
ativos = e.group_by("ano_trimestre", "nome_bandeira").agg(
    pl.col("quantidade_estabelecimentos_ativos").sum()
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
