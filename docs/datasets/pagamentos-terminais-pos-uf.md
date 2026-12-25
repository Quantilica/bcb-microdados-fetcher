---
dataset:
  id: pagamentos-terminais-pos-uf
  fonte: bcb-microdados
  titulo: "Meios de pagamento: terminais POS e PDV por UF"
  resumo: "Terminais POS (compartilhados, com chip) e PDV por UF e trimestre."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 2006-01, fim: em-curso}
  unidade: "um trimestre por UF"
  granularidade: {espacial: UF, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função INFRTERMDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, sigla_uf], colunas: 6}
  unidades_de_medida:
    quantidade_terminais_pos: "terminais"
    quantidade_terminais_pos_compartilhados: "terminais"
    quantidade_terminais_pos_chip: "terminais"
    quantidade_terminais_pdv: "terminais"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: terminais POS e PDV por UF

## Resumo

Terminais POS (compartilhados, com chip) e PDV por UF e trimestre.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-terminais-pos-uf` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 2006-01 a em-curso |
| Unidade (uma linha) | um trimestre por UF |
| Granularidade | espacial: UF; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função INFRTERMDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `sigla_uf` |
| Colunas | 6 |
| Unidades de medida | `quantidade_terminais_pos`: terminais; `quantidade_terminais_pos_compartilhados`: terminais; `quantidade_terminais_pos_chip`: terminais; `quantidade_terminais_pdv`: terminais |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `INFRTERMDA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_INFRTERMDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-terminais-pos-uf/pagamentos-terminais-pos-uf_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 2.055 linhas em 21 arquivo(s) anual(is) (2006 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre e UF, de 2006-T1 em diante.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `sigla_uf` | `UFTerminal` | texto | Sigla da UF do terminal (as 27, mais um valor para os sem UF). | — | — |
| `quantidade_terminais_pos` | `qtdTermPOS` | inteiro | Terminais POS (point of sale) instalados. | terminais | — |
| `quantidade_terminais_pos_compartilhados` | `qtdTermPOScompartilhados` | inteiro | Terminais POS compartilhados (aceitam mais de uma bandeira ou credenciadora). | terminais | — |
| `quantidade_terminais_pos_chip` | `qtdTermPOSchip` | inteiro | Terminais POS com leitor de chip. | terminais | — |
| `quantidade_terminais_pdv` | `qtdTermPDV` | inteiro | Terminais PDV (ponto de venda integrado ao caixa). | terminais | — |

## No lake

- Dataset `bcb-microdados/pagamentos-terminais-pos-uf`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-terminais-pos-uf.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- Os terminais com chip e os compartilhados são subconjuntos do total de POS; não os some entre si.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

t = pl.read_parquet("lake/bcb-microdados/pagamentos-terminais-pos-uf/**/*.parquet")
pos = (
    t.group_by("ano_trimestre")
    .agg(pl.col("quantidade_terminais_pos").sum())
    .sort("ano_trimestre")
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
