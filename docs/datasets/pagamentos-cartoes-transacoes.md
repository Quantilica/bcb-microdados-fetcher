---
dataset:
  id: pagamentos-cartoes-transacoes
  fonte: bcb-microdados
  titulo: "Meios de pagamento: cartões emitidos, ativos e transações"
  resumo: "Cartões emitidos e ativos e transações nacionais e internacionais por trimestre, bandeira, função, produto e modalidade do cartão."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 2011-01, fim: em-curso}
  unidade: "um trimestre por bandeira, função, produto e modalidade"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função Quantidadeetransacoesdecartoes), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_bandeira, nome_funcao_cartao, nome_produto, nome_modalidade], colunas: 11}
  unidades_de_medida:
    quantidade_cartoes_emitidos: "cartões"
    quantidade_cartoes_ativos: "cartões"
    quantidade_transacoes_nacionais: "transações"
    valor_transacoes_nacionais: "R$"
    quantidade_transacoes_internacionais: "transações"
    valor_transacoes_internacionais: "R$"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: cartões emitidos, ativos e transações

## Resumo

Cartões emitidos e ativos e transações nacionais e internacionais por trimestre, bandeira, função, produto e modalidade do cartão.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-cartoes-transacoes` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 2011-01 a em-curso |
| Unidade (uma linha) | um trimestre por bandeira, função, produto e modalidade |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função Quantidadeetransacoesdecartoes), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_bandeira`, `nome_funcao_cartao`, `nome_produto`, `nome_modalidade` |
| Colunas | 11 |
| Unidades de medida | `quantidade_cartoes_emitidos`: cartões; `quantidade_cartoes_ativos`: cartões; `quantidade_transacoes_nacionais`: transações; `valor_transacoes_nacionais`: R$; `quantidade_transacoes_internacionais`: transações; `valor_transacoes_internacionais`: R$ |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `Quantidadeetransacoesdecartoes(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_Quantidadeetransacoesdecartoes` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem **decrescente** (ou misturada) do período; o fetcher não depende da ordem, porque a resposta é pequena e nunca chega ao limite de 100.000 linhas.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-cartoes-transacoes/pagamentos-cartoes-transacoes_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 6.255 linhas em 16 arquivo(s) anual(is) (2011 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, bandeira, função, produto e modalidade do cartão, de 2011-T1 em diante.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_bandeira` | `nomeBandeira` | texto | Bandeira do cartão (Visa, Mastercard, Elo, American Express, Bandeira própria e outras), como a fonte publica. | — | — |
| `nome_funcao_cartao` | `nomeFuncao` | texto | Função do cartão: Crédito, Débito ou Pré-pago, como a fonte publica (a caixa varia: `Pré-Pago` aqui, `Pré-pago` nos demais conjuntos). | — | — |
| `nome_produto` | `produto` | texto | Produto do cartão (Básico Nacional, Básico Internacional, Gold, Corporativo, Empresarial e outros), como a fonte publica. | — | — |
| `nome_modalidade` | `modalidade` | texto | Modalidade do cartão quanto à emissão: Puro, Co-branded ou Híbrido. | — | — |
| `quantidade_cartoes_emitidos` | `qtdCartoesEmitidos` | inteiro | Cartões emitidos (vigentes) no fim do trimestre. | cartões | — |
| `quantidade_cartoes_ativos` | `qtdCartoesAtivos` | inteiro | Cartões ativos no trimestre (com ao menos uma transação, segundo o BCB). | cartões | — |
| `quantidade_transacoes_nacionais` | `qtdTransacoesNacionais` | inteiro | Transações no país no trimestre. | transações | — |
| `valor_transacoes_nacionais` | `valorTransacoesNacionais` | decimal | Valor das transações no país no trimestre. | R$ | — |
| `quantidade_transacoes_internacionais` | `qtdTransacoesInternacionais` | inteiro | Transações no exterior no trimestre. | transações | — |
| `valor_transacoes_internacionais` | `valorTransacoesInternacionais` | decimal | Valor das transações no exterior no trimestre. | R$ | — |

## No lake

- Dataset `bcb-microdados/pagamentos-cartoes-transacoes`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-cartoes-transacoes.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **O trimestre chega como texto** na função (nos demais conjuntos, como inteiro); o lake o grava como inteiro `AAAAT` em `ano_trimestre`.
- **A caixa dos nomes varia entre conjuntos** (`Pré-Pago` aqui, `Pré-pago` nos demais): normalize antes de cruzar com `pagamentos-cartoes-portador` ou `pagamentos-cartoes-desconto`.
- A função traz um trimestre a mais (o mais recente) do que as demais funções de cartões.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

cartoes = pl.read_parquet(
    "lake/bcb-microdados/pagamentos-cartoes-transacoes/**/*.parquet"
)
ativos = (
    cartoes.group_by("ano_trimestre")
    .agg(pl.col("quantidade_cartoes_ativos").sum())
    .sort("ano_trimestre")
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
