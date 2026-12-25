---
dataset:
  id: pagamentos-cartoes-desconto
  fonte: bcb-microdados
  titulo: "Meios de pagamento: taxa de desconto dos cartões"
  resumo: "Taxa média de desconto cobrada dos estabelecimentos, por trimestre, bandeira, função, forma de captura e faixa de parcelas."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 1999-01, fim: em-curso}
  unidade: "um trimestre por bandeira, função, forma de captura e faixa de parcelas"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função DESCONTODA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_bandeira, nome_funcao_cartao, nome_forma_captura, descricao_parcelas], colunas: 8}
  unidades_de_medida:
    quantidade_transacoes: "transações"
    valor_transacoes: "R$"
    percentual_taxa_media_desconto: "% do valor da transação"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: taxa de desconto dos cartões

## Resumo

Taxa média de desconto cobrada dos estabelecimentos, por trimestre, bandeira, função, forma de captura e faixa de parcelas.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-cartoes-desconto` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 1999-01 a em-curso |
| Unidade (uma linha) | um trimestre por bandeira, função, forma de captura e faixa de parcelas |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função DESCONTODA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_bandeira`, `nome_funcao_cartao`, `nome_forma_captura`, `descricao_parcelas` |
| Colunas | 8 |
| Unidades de medida | `quantidade_transacoes`: transações; `valor_transacoes`: R$; `percentual_taxa_media_desconto`: % do valor da transação |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `DESCONTODA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_DESCONTODA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-cartoes-desconto/pagamentos-cartoes-desconto_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 13.350 linhas em 28 arquivo(s) anual(is) (1999 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, bandeira, função, forma de captura e faixa de parcelas, de 1999-T1 em diante.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_bandeira` | `bandeira` | texto | Bandeira do cartão, como a fonte publica. | — | — |
| `nome_funcao_cartao` | `funcaoCartao` | texto | Função do cartão: Crédito, Débito ou Pré-pago. | — | — |
| `nome_forma_captura` | `formacaptura` | texto | Forma de captura da transação, como a fonte publica. | — | — |
| `descricao_parcelas` | `numeroparcelas` | texto | Faixa de parcelas da transação (1 parcela, 2 e 3 parcelas, 4 a 6 parcelas, 7 ou + parcelas). | — | — |
| `quantidade_transacoes` | `qtdDesconto` | inteiro | Número de transações a que o desconto se aplica no trimestre. | transações | — |
| `valor_transacoes` | `valorDesconto` | decimal | Valor associado às transações do recorte, no trimestre. O nome na fonte (`valorDesconto`) sugere o desconto cobrado, mas a razão com `quantidade_transacoes` (dezenas de reais por transação) tem a ordem de grandeza do valor transacionado: a interpretação é deduzida e a fonte não a confirma. | R$ | — |
| `percentual_taxa_media_desconto` | `txMediaDesconto` | número | Taxa média de desconto cobrada do estabelecimento sobre o valor da transação. | % do valor da transação | — |

## No lake

- Dataset `bcb-microdados/pagamentos-cartoes-desconto`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-cartoes-desconto.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **O nome `valorDesconto` da fonte engana.** A coluna `valor_transacoes` tem a ordem de grandeza do valor transacionado (dezenas de reais por transação em média), não a do desconto cobrado; a interpretação é deduzida e a fonte não a confirma. Use `percentual_taxa_media_desconto` para a taxa.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

d = pl.read_parquet("lake/bcb-microdados/pagamentos-cartoes-desconto/**/*.parquet")
taxa = (
    d.filter(pl.col("nome_funcao_cartao") == "Crédito")
    .group_by("ano_trimestre")
    .agg(pl.col("percentual_taxa_media_desconto").mean())
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
