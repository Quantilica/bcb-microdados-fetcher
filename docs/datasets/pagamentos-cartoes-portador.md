---
dataset:
  id: pagamentos-cartoes-portador
  fonte: bcb-microdados
  titulo: "Meios de pagamento: anuidade e programas de recompensa dos cartões"
  resumo: "Anuidade média e movimento dos programas de recompensa (pontos acumulados, adquiridos, convertidos e expirados) por trimestre, função, bandeira, produto e modalidade."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 1999-01, fim: em-curso}
  unidade: "um trimestre por função, bandeira, produto e modalidade"
  granularidade: {espacial: Brasil, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função PORTADORDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_funcao_cartao, nome_bandeira, nome_produto, nome_modalidade], colunas: 11}
  unidades_de_medida:
    valor_anuidade_media: "R$"
    quantidade_pontos_acumulados: "pontos"
    quantidade_pontos_adquiridos: "pontos"
    quantidade_pontos_convertidos: "pontos"
    quantidade_pontos_expirados: "pontos"
    valor_gasto_programa_recompensa: "R$"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: anuidade e programas de recompensa dos cartões

## Resumo

Anuidade média e movimento dos programas de recompensa (pontos acumulados, adquiridos, convertidos e expirados) por trimestre, função, bandeira, produto e modalidade.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-cartoes-portador` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 1999-01 a em-curso |
| Unidade (uma linha) | um trimestre por função, bandeira, produto e modalidade |
| Granularidade | espacial: Brasil; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função PORTADORDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_funcao_cartao`, `nome_bandeira`, `nome_produto`, `nome_modalidade` |
| Colunas | 11 |
| Unidades de medida | `valor_anuidade_media`: R$; `quantidade_pontos_acumulados`: pontos; `quantidade_pontos_adquiridos`: pontos; `quantidade_pontos_convertidos`: pontos; `quantidade_pontos_expirados`: pontos; `valor_gasto_programa_recompensa`: R$ |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `PORTADORDA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_PORTADORDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-cartoes-portador/pagamentos-cartoes-portador_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 6.965 linhas em 28 arquivo(s) anual(is) (1999 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, função, bandeira, produto e modalidade, de 1999-T1 em diante.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_funcao_cartao` | `funcaoCartao` | texto | Função do cartão: Crédito, Débito ou Pré-pago. | — | — |
| `nome_bandeira` | `bandeira` | texto | Bandeira do cartão, como a fonte publica. | — | — |
| `nome_produto` | `produto` | texto | Produto do cartão (Básico Nacional, Gold, Corporativo e outros). | — | — |
| `nome_modalidade` | `modalidade` | texto | Modalidade do cartão quanto à emissão: Puro, Co-branded ou Híbrido. | — | — |
| `valor_anuidade_media` | `tarifaAnuidadeMedia` | decimal | Tarifa de anuidade média cobrada do portador no trimestre. | R$ | — |
| `quantidade_pontos_acumulados` | `qtdPontosAcumulados` | inteiro | Pontos de programas de recompensa acumulados no trimestre. | pontos | — |
| `quantidade_pontos_adquiridos` | `qtdPontosAdquiridos` | inteiro | Pontos adquiridos (comprados) no trimestre. | pontos | — |
| `quantidade_pontos_convertidos` | `qtdPontosConvertidos` | inteiro | Pontos convertidos (resgatados) no trimestre. | pontos | — |
| `quantidade_pontos_expirados` | `qtdPontosExpirados` | inteiro | Pontos expirados no trimestre. | pontos | — |
| `valor_gasto_programa_recompensa` | `valorGastoProgramaRecompra` | decimal | Valor gasto com o programa de recompensa no trimestre. O nome na fonte (`valorGastoProgramaRecompra`) parece erro de grafia de recompensa; não confirmado. | R$ | — |

## No lake

- Dataset `bcb-microdados/pagamentos-cartoes-portador`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-cartoes-portador.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- Os pontos de recompensa só fazem sentido para cartões de crédito com programa; nos demais as colunas de pontos vêm zeradas.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

portador = pl.read_parquet(
    "lake/bcb-microdados/pagamentos-cartoes-portador/**/*.parquet"
)
anuidade = (
    portador.filter(pl.col("nome_funcao_cartao") == "Crédito")
    .group_by("ano_trimestre")
    .agg(pl.col("valor_anuidade_media").mean())
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
