---
dataset:
  id: pagamentos-meios-mensal
  fonte: bcb-microdados
  titulo: "Meios de pagamento: valor e quantidade por instrumento (mensal)"
  resumo: "Valor e quantidade mensais de transações por instrumento de pagamento (Pix, TED, TEC, cheque, boleto e DOC)."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "mensal, com defasagem de cerca de um mês"
  cobertura: {inicio: 2002-04, fim: em-curso}
  unidade: "um mês"
  granularidade: {espacial: Brasil, temporal: mês}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função MeiosdePagamentosMensalDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, competencia], colunas: 13}
  unidades_de_medida:
    milhares_transacoes_pix: "milhares (deduzida)"
    valor_pix: "R$ milhões (deduzida)"
    milhares_transacoes_ted: "milhares (deduzida)"
    valor_ted: "R$ milhões (deduzida)"
    milhares_transacoes_tec: "milhares (deduzida)"
    valor_tec: "R$ milhões (deduzida)"
    milhares_transacoes_cheque: "milhares (deduzida)"
    valor_cheque: "R$ milhões (deduzida)"
    milhares_transacoes_boleto: "milhares (deduzida)"
    valor_boleto: "R$ milhões (deduzida)"
    milhares_transacoes_doc: "milhares (deduzida)"
    valor_doc: "R$ milhões (deduzida)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: valor e quantidade por instrumento (mensal)

## Resumo

Valor e quantidade mensais de transações por instrumento de pagamento (Pix, TED, TEC, cheque, boleto e DOC).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-meios-mensal` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal, com defasagem de cerca de um mês |
| Cobertura | 2002-04 a em-curso |
| Unidade (uma linha) | um mês |
| Granularidade | espacial: Brasil; temporal: mês |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função MeiosdePagamentosMensalDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `competencia` |
| Colunas | 13 |
| Unidades de medida | `milhares_transacoes_pix`: milhares (deduzida); `valor_pix`: R$ milhões (deduzida); `milhares_transacoes_ted`: milhares (deduzida); `valor_ted`: R$ milhões (deduzida); `milhares_transacoes_tec`: milhares (deduzida); `valor_tec`: R$ milhões (deduzida); `milhares_transacoes_cheque`: milhares (deduzida); `valor_cheque`: R$ milhões (deduzida); `milhares_transacoes_boleto`: milhares (deduzida); `valor_boleto`: R$ milhões (deduzida); `milhares_transacoes_doc`: milhares (deduzida); `valor_doc`: R$ milhões (deduzida) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `MeiosdePagamentosMensalDA(AnoMes=@AnoMes)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@AnoMes='202501'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_MeiosdePagamentosMensalDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem **decrescente** (ou misturada) do período; o fetcher não depende da ordem, porque a série é pequena e nunca chega ao limite de 100.000 linhas.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 90 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-meios-mensal/pagamentos-meios-mensal_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 296 linhas em 25 arquivo(s) anual(is) (2002 a 2026); o último ano (2026) está em curso.
- Uma linha por mês, de 2002-04 em diante (o piso do ano de 2002 devolve a série a partir de abril); o último mês publicado é o anterior ao da coleta.
- Os instrumentos são Pix, TED, TEC, cheque, boleto e DOC. `TEC` e `DOC` chegam zerados nos meses mais recentes.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `competencia` | `AnoMes` | data | Mês de referência, publicado como AAAAMM e gravado como o primeiro dia do mês. | — | — |
| `milhares_transacoes_pix` | `quantidadePix` | decimal | Quantidade de transações com o Pix no mês, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `valor_pix` | `valorPix` | decimal | Valor transacionado com o Pix no mês. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `milhares_transacoes_ted` | `quantidadeTED` | decimal | Quantidade de transações com a TED no mês, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `valor_ted` | `valorTED` | decimal | Valor transacionado com a TED no mês. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `milhares_transacoes_tec` | `quantidadeTEC` | decimal | Quantidade de transações com a TEC (transferência especial de crédito) no mês, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `valor_tec` | `valorTEC` | decimal | Valor transacionado com a TEC (transferência especial de crédito) no mês. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `milhares_transacoes_cheque` | `quantidadeCheque` | decimal | Quantidade de transações com o cheque no mês, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `valor_cheque` | `valorCheque` | decimal | Valor transacionado com o cheque no mês. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `milhares_transacoes_boleto` | `quantidadeBoleto` | decimal | Quantidade de transações com o boleto de pagamento no mês, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `valor_boleto` | `valorBoleto` | decimal | Valor transacionado com o boleto de pagamento no mês. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |
| `milhares_transacoes_doc` | `quantidadeDOC` | decimal | Quantidade de transações com o DOC (documento de ordem de crédito) no mês, em milhares. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | milhares (deduzida) | — |
| `valor_doc` | `valorDOC` | decimal | Valor transacionado com o DOC (documento de ordem de crédito) no mês. A fonte não declara a unidade; a deduzida confere com o Pix (R$ 3,9 trilhões e 8,1 bilhões de transações em 2026-10 aparecem como 3.884.414,51 e 8.123.083,24). | R$ milhões (deduzida) | — |

## No lake

- Dataset `bcb-microdados/pagamentos-meios-mensal`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`competencia`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-meios-mensal.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Unidades deduzidas.** A fonte não declara a unidade: pela ordem de grandeza (o Pix de 2026-10 aparece como 3.884.414,51 e 8.123.083,24), os valores estão em R$ milhões e as quantidades em milhares. Nas funções detalhadas (`pagamentos-operacoes-intrabancarias`, `pagamentos-transacoes-canal`, `pagamentos-cartoes-*`) valores estão em R$ e quantidades em unidades.
- **A série mensal e a trimestral não somam entre si**: os instrumentos do trimestral são mais numerosos (cartões, saques, convênios, intrabancárias).
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

mensal = pl.read_parquet("lake/bcb-microdados/pagamentos-meios-mensal/**/*.parquet")
pix = mensal.sort("competencia").select(
    "competencia", "valor_pix", "milhares_transacoes_pix"
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
