---
dataset:
  id: pagamentos-cartoes-intercambio
  fonte: bcb-microdados
  titulo: "Meios de pagamento: tarifa de intercâmbio dos cartões"
  resumo: "Valor, quantidade de transações e tarifa de intercâmbio ponderada por trimestre, produto, bandeira, função, forma de captura, segmento do estabelecimento e faixa de parcelas."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 1999-01, fim: em-curso}
  unidade: "um trimestre por produto, bandeira, função, forma de captura, segmento e faixa de parcelas"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função INTERCAMDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_produto, nome_bandeira, nome_funcao_cartao, nome_forma_captura, codigo_segmento, descricao_parcelas], colunas: 10}
  unidades_de_medida:
    valor_transacoes: "R$"
    quantidade_transacoes: "transações"
    percentual_tarifa_intercambio_ponderada: "% do valor da transação"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: tarifa de intercâmbio dos cartões

## Resumo

Valor, quantidade de transações e tarifa de intercâmbio ponderada por trimestre, produto, bandeira, função, forma de captura, segmento do estabelecimento e faixa de parcelas.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-cartoes-intercambio` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 1999-01 a em-curso |
| Unidade (uma linha) | um trimestre por produto, bandeira, função, forma de captura, segmento e faixa de parcelas |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função INTERCAMDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_produto`, `nome_bandeira`, `nome_funcao_cartao`, `nome_forma_captura`, `codigo_segmento`, `descricao_parcelas` |
| Colunas | 10 |
| Unidades de medida | `valor_transacoes`: R$; `quantidade_transacoes`: transações; `percentual_tarifa_intercambio_ponderada`: % do valor da transação |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `INTERCAMDA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_INTERCAMDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-cartoes-intercambio/pagamentos-cartoes-intercambio_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 684.193 linhas em 28 arquivo(s) anual(is) (1999 a 2026); o último ano (2026) está em curso.
- É o maior dos 12 conjuntos (684 mil linhas): de 2,7 mil linhas por trimestre em 2014 a cerca de 18 mil em 2025 (um recorte por produto, bandeira, função, forma de captura, segmento e faixa de parcelas). O pedido de um ano (4 trimestres, cerca de 74 mil linhas em 2025) cabe nas 100.000 linhas que a fonte devolve; se um ano passar disso, a coleta falha em vez de gravar o ano cortado.
- O código de segmento é texto (`-1` quando o estabelecimento não é classificado).

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_produto` | `produto` | texto | Produto do cartão (Básico Nacional, Gold, Corporativo e outros). | — | — |
| `nome_bandeira` | `bandeira` | texto | Bandeira do cartão, como a fonte publica. | — | — |
| `nome_funcao_cartao` | `funcaoCartao` | texto | Função do cartão: Crédito, Débito ou Pré-pago. | — | — |
| `nome_forma_captura` | `formacaptura` | texto | Forma de captura da transação (presencial com chip, presencial com tarja, não presencial e outras), como a fonte publica. | — | — |
| `codigo_segmento` | `segmento` | texto | Código do segmento de atividade do estabelecimento (28 códigos, entre eles 401 a 4xx; `-1` quando não classificado), texto como a fonte publica. | — | — |
| `descricao_parcelas` | `numeroparcelas` | texto | Faixa de parcelas da transação (1 parcela, 2 e 3 parcelas, 4 a 6 parcelas, 7 ou + parcelas). | — | — |
| `valor_transacoes` | `valorTransacoes` | decimal | Valor das transações do recorte no trimestre. | R$ | — |
| `quantidade_transacoes` | `qtdTransacoes` | inteiro | Número de transações do recorte no trimestre. | transações | — |
| `percentual_tarifa_intercambio_ponderada` | `tarifaIntercambioPonderada` | número | Tarifa de intercâmbio média do recorte, ponderada pelo valor das transações. | % do valor da transação | — |

## No lake

- Dataset `bcb-microdados/pagamentos-cartoes-intercambio`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-cartoes-intercambio.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Média ponderada não se soma.** `percentual_tarifa_intercambio_ponderada` já é ponderada dentro do recorte; para agregar recortes, pondere de novo por `valor_transacoes`.
- Valores em R$ e quantidades em unidades (ver a observação sobre unidades em `pagamentos-meios-mensal`).
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

ic = pl.scan_parquet(
    "lake/bcb-microdados/pagamentos-cartoes-intercambio/**/*.parquet",
    hive_partitioning=True,
)
tarifa = (
    ic.group_by("ano_trimestre")
    .agg(
        (
            pl.col("percentual_tarifa_intercambio_ponderada").cast(pl.Float64)
            * pl.col("valor_transacoes").cast(pl.Float64)
        ).sum()
        / pl.col("valor_transacoes").cast(pl.Float64).sum()
    )
    .sort("ano_trimestre")
    .collect()
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
