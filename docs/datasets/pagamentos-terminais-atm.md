---
dataset:
  id: pagamentos-terminais-atm
  fonte: bcb-microdados
  titulo: "Meios de pagamento: terminais ATM por UF"
  resumo: "Terminais ATM por UF, função, localização e tipo de compartilhamento, por trimestre."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "trimestral, com defasagem de cerca de um trimestre"
  cobertura: {inicio: 2006-01, fim: em-curso}
  unidade: "um trimestre por UF, função, localização e compartilhamento"
  granularidade: {espacial: UF, temporal: trimestre}
  formato_bruto: "JSON da API OData Olinda (MPV_DadosAbertos v1, função ESTATATMDA), um arquivo por ano"
  lake: {estado: convertido, particoes: [ano], chave: [ano, ano_trimestre, nome_funcao_terminal, nome_localizacao, nome_tipo_compartilhamento, sigla_uf], colunas: 6}
  unidades_de_medida:
    quantidade_terminais: "terminais"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Meios de pagamento: terminais ATM por UF

## Resumo

Terminais ATM por UF, função, localização e tipo de compartilhamento, por trimestre.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pagamentos-terminais-atm` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | trimestral, com defasagem de cerca de um trimestre |
| Cobertura | 2006-01 a em-curso |
| Unidade (uma linha) | um trimestre por UF, função, localização e compartilhamento |
| Granularidade | espacial: UF; temporal: trimestre |
| Formato bruto | JSON da API OData Olinda (MPV_DadosAbertos v1, função ESTATATMDA), um arquivo por ano |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `ano_trimestre`, `nome_funcao_terminal`, `nome_localizacao`, `nome_tipo_compartilhamento`, `sigla_uf` |
| Colunas | 6 |
| Unidades de medida | `quantidade_terminais`: terminais |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta a função OData `ESTATATMDA(trimestre=@trimestre)` do serviço Olinda `MPV_DadosAbertos` v1 (meios de pagamento), com um pedido por ano: o parâmetro é um **piso** (`@trimestre='20251'` devolve dessa data em diante) e o fetcher fica só com as linhas do ano. Os conjuntos de entidades `_ESTATATMDA` do mesmo serviço, e as opções `$filter`, `$orderby` e `$skip` nas funções, respondem erro 500 (sondado em 2026-12-25): o fetcher nunca os usa.
- A função devolve as linhas em ordem crescente do período; o fetcher confere a ordem e, se a resposta chega ao limite de 100.000 linhas sem passar do ano pedido, recusa a coleta (resposta truncada).
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. O ano corrente é rebaixado inteiro a cada execução; um ano fechado congela 200 dias depois de 31 de dezembro (a fonte publica com defasagem de um trimestre ou mais).
- No bruto, cada ano é `pagamentos-terminais-atm/pagamentos-terminais-atm_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 51.702 linhas em 21 arquivo(s) anual(is) (2006 a 2026); o último ano (2026) está em curso.
- Uma linha por trimestre, UF, função, localização e compartilhamento do terminal, de 2006-T1 em diante; é o maior depois do intercâmbio (cerca de 52 mil linhas).

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano_trimestre` | `trimestre` | inteiro | Trimestre da observação no formato AAAAT (20253 é o 3º trimestre de 2025). | — | — |
| `nome_funcao_terminal` | `codFuncaoTerminal` | texto | Função do terminal ATM (Saque, Depósito, Extrato/Saldo, Dispensador de cheques e outras). Apesar do `cod` no nome da fonte, é o nome, não um código. | — | — |
| `nome_localizacao` | `codLocalizacao` | texto | Onde o terminal fica (Agências e postos de atendimento, Antessalas de autoatendimento, Posto de atendimento eletrônico). Nulo em parte das linhas. Apesar do `cod` no nome da fonte, é o nome. | — | — |
| `nome_tipo_compartilhamento` | `codTipoCompartilhamento` | texto | Acesso ao terminal: Acesso aberto ou Acesso restrito. Nulo em parte das linhas. Apesar do `cod` no nome da fonte, é o nome. | — | — |
| `sigla_uf` | `UF_Terminal` | texto | Sigla da UF do terminal; `00` marca os terminais sem UF informada. | — | — |
| `quantidade_terminais` | `qtdTerminal` | inteiro | Terminais ATM do recorte. | terminais | — |

## No lake

- Dataset `bcb-microdados/pagamentos-terminais-atm`, particionado por `ano` (do período): um Parquet por ano. A coluna do período fica no dado (`ano_trimestre`) e a partição `ano` vem dele.
- O Parquet é tipado pelo contrato de colunas `contratos/pagamentos-terminais-atm.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **`UF_Terminal` tem o valor `00`** (sem UF informada).
- **`codFuncaoTerminal`, `codLocalizacao` e `codTipoCompartilhamento` não são códigos**: trazem o nome (Saque, Agências e postos de atendimento, Acesso aberto). O lake os nomeia `nome_*`.
- **O último trimestre pode estar incompleto ou ainda não publicado.** A fonte publica com defasagem de um trimestre ou mais; o último ano do lake pode ter só parte dos trimestres.

## Exemplos

```python
import polars as pl

a = pl.read_parquet("lake/bcb-microdados/pagamentos-terminais-atm/**/*.parquet")
atm = (
    a.group_by("ano_trimestre")
    .agg(pl.col("quantidade_terminais").sum())
    .sort("ano_trimestre")
)
```

## Referências

- Especificação do serviço Olinda `MPV_DadosAbertos` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/MPV_DadosAbertos/versao/v1/odata/$metadata
- Os nomes das funções (siglas como `INFRESTADA`) não são documentados pela fonte; os títulos dos datasets descrevem o conteúdo deduzido dos campos.
