---
dataset:
  id: pagamentos-meios-trimestral
  fonte: bcb-microdados
  titulo: "Meios de pagamento: valor e quantidade por instrumento (trimestral)"
  resumo: "Valor e quantidade trimestrais de transações por instrumento de pagamento, com cartões, saques, convênios e transferências intrabancárias além dos da série mensal."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 2015-01, fim: em-curso}
  unidade: "um trimestre"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função MeiosdePagamentosTrimestralDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, data_fim_trimestre], colunas: 27}
  unidades_de_medida:
    valor_pix: "R$ milhões (deduzida)"
    valor_ted: "R$ milhões (deduzida)"
    valor_tec: "R$ milhões (deduzida)"
    valor_cheque: "R$ milhões (deduzida)"
    valor_boleto: "R$ milhões (deduzida)"
    valor_doc: "R$ milhões (deduzida)"
    valor_cartao_credito: "R$ milhões (deduzida)"
    valor_cartao_debito: "R$ milhões (deduzida)"
    valor_cartao_pre_pago: "R$ milhões (deduzida)"
    valor_transferencia_intrabancaria: "R$ milhões (deduzida)"
    valor_convenios: "R$ milhões (deduzida)"
    valor_debito_direto: "R$ milhões (deduzida)"
    valor_saques: "R$ milhões (deduzida)"
    milhares_transacoes_pix: "milhares (deduzida)"
    milhares_transacoes_ted: "milhares (deduzida)"
    milhares_transacoes_tec: "milhares (deduzida)"
    milhares_transacoes_cheque: "milhares (deduzida)"
    milhares_transacoes_boleto: "milhares (deduzida)"
    milhares_transacoes_doc: "milhares (deduzida)"
    milhares_transacoes_cartao_credito: "milhares (deduzida)"
    milhares_transacoes_cartao_debito: "milhares (deduzida)"
    milhares_transacoes_cartao_pre_pago: "milhares (deduzida)"
    milhares_transacoes_transferencia_intrabancaria: "milhares (deduzida)"
    milhares_transacoes_convenios: "milhares (deduzida)"
    milhares_transacoes_debito_direto: "milhares (deduzida)"
    milhares_transacoes_saques: "milhares (deduzida)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: valor e quantidade por instrumento (trimestral)

## Resumo

Valor e quantidade trimestrais de transações por instrumento de pagamento, com cartões, saques, convênios e transferências intrabancárias além dos da série mensal.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-meios-trimestral` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 2015-01 a em-curso |
| Unidade (uma linha) | um trimestre |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função MeiosdePagamentosTrimestralDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `data_fim_trimestre` |
| Colunas | 27 |
| Unidades de medida | `valor_pix`: R$ milhões (deduzida); `valor_ted`: R$ milhões (deduzida); `valor_tec`: R$ milhões (deduzida); `valor_cheque`: R$ milhões (deduzida); `valor_boleto`: R$ milhões (deduzida); `valor_doc`: R$ milhões (deduzida); `valor_cartao_credito`: R$ milhões (deduzida); `valor_cartao_debito`: R$ milhões (deduzida); `valor_cartao_pre_pago`: R$ milhões (deduzida); `valor_transferencia_intrabancaria`: R$ milhões (deduzida); `valor_convenios`: R$ milhões (deduzida); `valor_debito_direto`: R$ milhões (deduzida); `valor_saques`: R$ milhões (deduzida); `milhares_transacoes_pix`: milhares (deduzida); `milhares_transacoes_ted`: milhares (deduzida); `milhares_transacoes_tec`: milhares (deduzida); `milhares_transacoes_cheque`: milhares (deduzida); `milhares_transacoes_boleto`: milhares (deduzida); `milhares_transacoes_doc`: milhares (deduzida); `milhares_transacoes_cartao_credito`: milhares (deduzida); `milhares_transacoes_cartao_debito`: milhares (deduzida); `milhares_transacoes_cartao_pre_pago`: milhares (deduzida); `milhares_transacoes_transferencia_intrabancaria`: milhares (deduzida); `milhares_transacoes_convenios`: milhares (deduzida); `milhares_transacoes_debito_direto`: milhares (deduzida); `milhares_transacoes_saques`: milhares (deduzida) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `MeiosdePagamentosTrimestralDA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_MeiosdePagamentosTrimestralDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem **decrescente** (ou misturada) do período; o fetcher não depende da ordem, porque a série é pequena e nunca chega ao limite de 100.000 linhas.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-meios-trimestral/pagamentos-meios-trimestral_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 47 linhas em 12 arquivo(s) anual(is) (2015 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, de 2015-03-31 em diante. Traz 13 instrumentos: os seis da série mensal mais cartões de crédito, débito e pré-pago, transferência intrabancária, convênios, débito direto e saques.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_fim_trimestre` | `datatrimestre` | data | Último dia do trimestre de referência (por exemplo 2026-09-30). | — | — |
| `valor_pix` | `valorPix` | decimal | Valor transacionado com o Pix no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_ted` | `valorTED` | decimal | Valor transacionado com a TED no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_tec` | `valorTEC` | decimal | Valor transacionado com a TEC (transferência especial de crédito) no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_cheque` | `valorCheque` | decimal | Valor transacionado com o cheque no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_boleto` | `valorBoleto` | decimal | Valor transacionado com o boleto de pagamento no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_doc` | `valorDOC` | decimal | Valor transacionado com o DOC (documento de ordem de crédito) no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_cartao_credito` | `valorCartaoCredito` | decimal | Valor transacionado com o cartão de crédito no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_cartao_debito` | `valorCartaoDebito` | decimal | Valor transacionado com o cartão de débito no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_cartao_pre_pago` | `valorCartaoPrePago` | decimal | Valor transacionado com o cartão pré-pago no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_transferencia_intrabancaria` | `valorTransIntrabancaria` | decimal | Valor transacionado com a transferência intrabancária no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_convenios` | `valorConvenios` | decimal | Valor transacionado com os convênios (arrecadação de contas) no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_debito_direto` | `valorDebitoDireto` | decimal | Valor transacionado com o débito direto autorizado no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `valor_saques` | `valorSaques` | decimal | Valor transacionado com os saques no período. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `milhares_transacoes_pix` | `quantidadePix` | decimal | Quantidade de transações com o Pix no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_ted` | `quantidadeTED` | decimal | Quantidade de transações com a TED no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_tec` | `quantidadeTEC` | decimal | Quantidade de transações com a TEC (transferência especial de crédito) no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_cheque` | `quantidadeCheque` | decimal | Quantidade de transações com o cheque no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_boleto` | `quantidadeBoleto` | decimal | Quantidade de transações com o boleto de pagamento no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_doc` | `quantidadeDOC` | decimal | Quantidade de transações com o DOC (documento de ordem de crédito) no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_cartao_credito` | `quantidadeCartaoCredito` | decimal | Quantidade de transações com o cartão de crédito no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_cartao_debito` | `quantidadeCartaoDebito` | decimal | Quantidade de transações com o cartão de débito no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_cartao_pre_pago` | `quantidadeCartaoPrePago` | decimal | Quantidade de transações com o cartão pré-pago no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_transferencia_intrabancaria` | `quantidadeTransIntrabancaria` | decimal | Quantidade de transações com a transferência intrabancária no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_convenios` | `quantidadeConvenios` | decimal | Quantidade de transações com os convênios (arrecadação de contas) no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_debito_direto` | `quantidadeDebitoDireto` | decimal | Quantidade de transações com o débito direto autorizado no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `milhares_transacoes_saques` | `quantidadeSaques` | decimal | Quantidade de transações com os saques no período, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |

## No lake

- Dataset `bcb-microdados/pagamentos-meios-trimestral`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`data_fim_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-meios-trimestral.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Unidades deduzidas**, como na série mensal: valores em R$ milhões e quantidades em milhares (a fonte não declara).
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

tri = pl.read_parquet("lake/bcb-microdados/pagamentos-meios-trimestral/**/*.parquet")
cartoes = tri.sort("data_fim_trimestre").select(
    "data_fim_trimestre", "valor_cartao_credito", "valor_cartao_debito"
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
