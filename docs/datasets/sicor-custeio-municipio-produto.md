---
dataset:
  id: sicor-custeio-municipio-produto
  fonte: bcb-microdados
  titulo: "Crédito rural (SICOR): custeio por município e produto"
  resumo: "Valor e área do crédito rural de custeio por mês de emissão, município, produto, programa, fonte de recursos, modalidade e atividade."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "mensal; a fonte aceita registros tardios, por isso o fetcher refaz os últimos três meses"
  cobertura: {inicio: 2013-01, fim: em-curso}
  unidade: "um recorte de mês de emissão, município, produto, programa, subprograma, fonte, seguro, modalidade e atividade"
  granularidade: {espacial: município, temporal: mês de emissão}
  formato_bruto: "JSON da API OData Olinda (SICOR v2, conjunto de entidades CusteioMunicipioProduto), um arquivo por ano de emissão"
  lake: {estado: convertido, particoes: [ano], chave: [ano, nome_produto, ano_emissao, mes_emissao, codigo_programa, codigo_subprograma, codigo_fonte_recurso, codigo_tipo_seguro, codigo_uf_bcb, codigo_produto, codigo_municipio_bcb, codigo_atividade, codigo_modalidade, codigo_municipio_ibge], colunas: 16}
  unidades_de_medida:
    valor_custeio: "R$"
    area_custeio: "ha (deduzida)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Crédito rural (SICOR): custeio por município e produto

## Resumo

Valor e área do crédito rural de custeio por mês de emissão, município, produto, programa, fonte de recursos, modalidade e atividade.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/sicor-custeio-municipio-produto` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal; a fonte aceita registros tardios, por isso o fetcher refaz os últimos três meses |
| Cobertura | 2013-01 a em-curso |
| Unidade (uma linha) | um recorte de mês de emissão, município, produto, programa, subprograma, fonte, seguro, modalidade e atividade |
| Granularidade | espacial: município; temporal: mês de emissão |
| Formato bruto | JSON da API OData Olinda (SICOR v2, conjunto de entidades CusteioMunicipioProduto), um arquivo por ano de emissão |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `nome_produto`, `ano_emissao`, `mes_emissao`, `codigo_programa`, `codigo_subprograma`, `codigo_fonte_recurso`, `codigo_tipo_seguro`, `codigo_uf_bcb`, `codigo_produto`, `codigo_municipio_bcb`, `codigo_atividade`, `codigo_modalidade`, `codigo_municipio_ibge` |
| Colunas | 16 |
| Unidades de medida | `valor_custeio`: R$; `area_custeio`: ha (deduzida) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `CusteioMunicipioProduto` do serviço Olinda `SICOR` v2, **um pedido por mês** de emissão (`$filter=AnoEmissao eq 'AAAA' and MesEmissao eq 'MM'`, `$top=100000`), do ano inteiro. O 500 que o plano de janeiro registrou nesse conjunto vinha de `$top` acima de 100 mil e do `$skip`, que dá 500 em qualquer conjunto do serviço; com o filtro por ano e mês e `$top` até 100.000 o conjunto responde (conferido em 2026-12-25). Um mês com 100 mil linhas ou mais é tratado como resposta truncada e faz a coleta falhar.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. A cada execução do ano corrente o fetcher refaz os três meses que antecedem o último mês guardado (registros tardios) e troca no arquivo as linhas dessa janela; um ano fechado congela 120 dias depois de 31 de dezembro.
- Os dados começam em 2013-01 (2012 volta vazio). No bruto, cada ano é `sicor-custeio-municipio-produto/sicor-custeio-municipio-produto_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 592.891 linhas em 2 arquivo(s) anual(is) (2025 a 2026); o último ano (2026) está em curso.
- Uma linha por recorte (ano, mês, município, produto, programa, subprograma, fonte, seguro, modalidade, atividade) com valor de custeio e área. O Estado e o município acompanham cada linha.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `nome_municipio` | `Municipio` | texto | Nome do município, como a fonte publica (maiúsculas, sem acento). | — | — |
| `nome_produto` | `nomeProduto` | texto | Produto financiado (BOVINOS, SOJA, MILHO e outros). A fonte escreve o nome entre aspas duplas (`"BOVINOS"`) e o lake as mantém. | — | — |
| `ano_emissao` | `AnoEmissao` | inteiro | Ano de emissão (contratação) do crédito. Coincide com a partição ano. | — | — |
| `mes_emissao` | `MesEmissao` | inteiro | Mês de emissão do crédito (1 a 12; a fonte escreve 01 a 12). | — | — |
| `codigo_programa` | `cdPrograma` | texto | Código do programa de crédito rural do SICOR (quatro dígitos, com os zeros à esquerda, como a fonte publica). O nome do programa está no conjunto `ProgramaSubprograma` do SICOR, que este fetcher não coleta. | — | — |
| `codigo_subprograma` | `cdSubPrograma` | texto | Código do subprograma. Mesmo código tem tamanhos diferentes na fonte (`1` e `0056`); mantido como publicado. | — | — |
| `codigo_fonte_recurso` | `cdFonteRecurso` | texto | Código da fonte de recursos do financiamento (por exemplo 0300, 0502), com os zeros à esquerda. | — | — |
| `codigo_tipo_seguro` | `cdTipoSeguro` | texto | Código do tipo de seguro da operação, como a fonte publica (a fonte não traz a tabela de códigos). | — | — |
| `codigo_uf_bcb` | `cdEstado` | texto | Código da UF no BCB, como a fonte publica (sem zero à esquerda). Não é o do IBGE: é o índice das UFs na ordem alfabética das siglas (1 é AC, 24 é RS, 28 é TO; o 9 não aparece nos dados). | — | — |
| `valor_custeio` | `VlCusteio` | decimal | Valor financiado em operações de custeio no recorte (ano, mês, município, produto, programa, subprograma, fonte, seguro, modalidade, atividade). | R$ | — |
| `codigo_produto` | `cdProduto` | texto | Código do produto financiado, como a fonte publica (nos dados, 1300 acompanha o produto BOVINOS). | — | — |
| `codigo_municipio_bcb` | `codCadMu` | texto | Código do município no cadastro do BCB (4 ou 5 dígitos, sem zeros à esquerda). Não é o do IBGE; para o IBGE use `codigo_municipio_ibge` (a correspondência é um para um: 5.504 códigos conferidos em 2025 e 2026). | — | — |
| `codigo_atividade` | `Atividade` | texto | Código da atividade financiada, como a fonte publica: 1 e 2 (agrícola e pecuária no SICOR; nos dados, 2 acompanha produtos como bovinos). | — | — |
| `codigo_modalidade` | `cdModalidade` | texto | Código da modalidade de crédito, como a fonte publica. | — | — |
| `codigo_municipio_ibge` | `codIbge` | texto | Código IBGE do município (7 dígitos). Junta com `ibge-referencia/municipios` (`codigo_municipio_ibge`). | — | — |
| `area_custeio` | `AreaCusteio` | decimal | Área financiada em operações de custeio, no recorte, em hectares (unidade deduzida: a fonte não a declara). Zero quando a fonte não registra a área. | ha (deduzida) | — |

## No lake

- Dataset `bcb-microdados/sicor-custeio-municipio-produto`, particionado por `ano` (de emissão): um Parquet por ano. `ano_emissao` e `mes_emissao` ficam no dado como inteiros; a partição `ano` vem do primeiro.
- O Parquet é tipado pelo contrato de colunas `contratos/sicor-custeio-municipio-produto.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Município: dois códigos.** `codigo_municipio_ibge` (7 dígitos) junta direto com `ibge-referencia/municipios` (`codigo_municipio_ibge`). `codigo_municipio_bcb` é o código do cadastro de municípios do BCB (4 ou 5 dígitos, **sem zeros à esquerda**) e não existe no `ibge-referencia`; a correspondência BCB para IBGE sai destes próprios dados (pares `codigo_municipio_bcb` e `codigo_municipio_ibge` de `sicor-custeio-municipio-produto` e `sicor-municipio-finalidade`) e é um para um: 5.504 códigos do BCB, sem ambiguidade, conferidos em 2025 e 2026.
- **O nome do produto vem entre aspas duplas** (`"BOVINOS"`) na fonte e assim fica no lake.
- **Código de UF é o do BCB, não o do IBGE**: é o índice das UFs na ordem alfabética das siglas (1 é AC, 24 é RS, 28 é TO). Use `sigla_uf` (quando existe) ou o município IBGE para chegar à UF.
- **Os campos de tabela (programa, subprograma, fonte, modalidade, produto, seguro) são códigos sem tabela de nomes aqui.** O SICOR publica os nomes de programa e subprograma em conjuntos que este fetcher não coleta (`ProgramaSubprograma`).
- **O mês é o de emissão (contratação)**, não o de liquidação; registros tardios fazem a série dos últimos meses crescer em coletas seguintes.

## Exemplos

```python
import polars as pl

c = pl.scan_parquet(
    "lake/bcb-microdados/sicor-custeio-municipio-produto/**/*.parquet",
    hive_partitioning=True,
)
soja = (
    c.filter(pl.col("nome_produto").str.contains("SOJA"))
    .group_by("codigo_municipio_ibge")
    .agg(pl.col("valor_custeio").sum())
    .collect()
)
```

## Referências

- Especificação do serviço Olinda `SICOR` v2 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/$metadata
- Os outros 14 conjuntos do serviço (por UF, região, instituição e faixa, sem município) não são coletados.
