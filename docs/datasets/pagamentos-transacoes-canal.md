---
dataset:
  id: pagamentos-transacoes-canal
  fonte: bcb-microdados
  titulo: "Meios de pagamento: transações por canal de acesso"
  resumo: "Quantidade e valor de transações por canal de acesso (ATM, agência, central, correspondente), produto e tipo de acesso ao ATM, por trimestre."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 2005-01, fim: em-curso}
  unidade: "um trimestre por canal de acesso, produto e acesso ao ATM"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função TRANSOPADA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_canal_acesso, nome_produto, nome_acesso_atm], colunas: 6}
  unidades_de_medida:
    quantidade_transacoes: "transações"
    valor_transacoes: "R$"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: transações por canal de acesso

## Resumo

Quantidade e valor de transações por canal de acesso (ATM, agência, central, correspondente), produto e tipo de acesso ao ATM, por trimestre.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-transacoes-canal` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 2005-01 a em-curso |
| Unidade (uma linha) | um trimestre por canal de acesso, produto e acesso ao ATM |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função TRANSOPADA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_canal_acesso`, `nome_produto`, `nome_acesso_atm` |
| Colunas | 6 |
| Unidades de medida | `quantidade_transacoes`: transações; `valor_transacoes`: R$ |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `TRANSOPADA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_TRANSOPADA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-transacoes-canal/pagamentos-transacoes-canal_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 6.647 linhas em 22 arquivo(s) anual(is) (2005 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, canal de acesso, produto e tipo de acesso ao ATM, de 2005-T1 em diante.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_canal_acesso` | `canalAcesso` | texto | Canal de acesso (ATM, Agências, Centrais de Atendimento, Correspondentes no País e outros). Nulo em algumas linhas. | — | — |
| `nome_produto` | `produto` | texto | Produto ou serviço transacionado (Boletos e Convênios, Depósito, Empréstimos e Financiamentos, Consulta Saldo/Extrato e outros). | — | — |
| `nome_acesso_atm` | `acessoATM` | texto | Detalhe do acesso por ATM (Acesso aberto com cartão próprio ou de terceiro, Acesso restrito) ou Não aplicável. Nulo em parte das linhas. | — | — |
| `quantidade_transacoes` | `qtdTransacoes` | inteiro | Número de transações no trimestre. | transações | — |
| `valor_transacoes` | `valorTransacoes` | decimal | Valor das transações no trimestre. | R$ | — |

## No lake

- Dataset `bcb-microdados/pagamentos-transacoes-canal`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-transacoes-canal.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Valores em R$ (e não em milhões).** `nome_canal_acesso` e `nome_acesso_atm` têm nulos.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

t = pl.read_parquet("lake/bcb-microdados/pagamentos-transacoes-canal/**/*.parquet")
canal = t.group_by("ano_trimestre", "nome_canal_acesso").agg(
    pl.col("quantidade_transacoes").sum()
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
