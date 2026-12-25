---
dataset:
  id: sicor-municipio-finalidade
  fonte: bcb-microdados
  titulo: "Crédito rural (SICOR): município e finalidade"
  resumo: "Quantidade e valor das operações de custeio, investimento, comercialização e industrialização por mês de emissão, município, programa, subprograma, fonte de recursos e atividade."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "mensal; a fonte aceita registros tardios, por isso o fetcher refaz os últimos três meses"
  cobertura: {inicio: 2013-01, fim: em-curso}
  unidade: "um recorte de mês de emissão, município, programa, subprograma, fonte e atividade"
  granularidade: {espacial: município, temporal: mês de emissão}
  formato_bruto: "JSON da API OData Olinda (SICOR v2, conjunto de entidades CusteioInvestimentoComercialIndustrialSemFiltros), um arquivo por ano de emissão"
  lake: {estado: convertido, particoes: [ano], chave: [ano, codigo_uf_bcb, codigo_municipio_bcb, ano_emissao, mes_emissao, codigo_programa, codigo_subprograma, codigo_fonte_recurso, codigo_atividade, codigo_municipio_ibge], colunas: 21}
  unidades_de_medida:
    quantidade_custeio: "operações"
    valor_custeio: "R$"
    quantidade_investimento: "operações"
    valor_investimento: "R$"
    quantidade_comercializacao: "operações"
    valor_comercializacao: "R$"
    quantidade_industrializacao: "operações"
    valor_industrializacao: "R$"
    area_custeio: "ha (deduzida)"
    area_investimento: "ha (deduzida)"
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Crédito rural (SICOR): município e finalidade

## Resumo

Quantidade e valor das operações de custeio, investimento, comercialização e industrialização por mês de emissão, município, programa, subprograma, fonte de recursos e atividade.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/sicor-municipio-finalidade` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal; a fonte aceita registros tardios, por isso o fetcher refaz os últimos três meses |
| Cobertura | 2013-01 a em-curso |
| Unidade (uma linha) | um recorte de mês de emissão, município, programa, subprograma, fonte e atividade |
| Granularidade | espacial: município; temporal: mês de emissão |
| Formato bruto | JSON da API OData Olinda (SICOR v2, conjunto de entidades CusteioInvestimentoComercialIndustrialSemFiltros), um arquivo por ano de emissão |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `codigo_uf_bcb`, `codigo_municipio_bcb`, `ano_emissao`, `mes_emissao`, `codigo_programa`, `codigo_subprograma`, `codigo_fonte_recurso`, `codigo_atividade`, `codigo_municipio_ibge` |
| Colunas | 21 |
| Unidades de medida | `quantidade_custeio`: operações; `valor_custeio`: R$; `quantidade_investimento`: operações; `valor_investimento`: R$; `quantidade_comercializacao`: operações; `valor_comercializacao`: R$; `quantidade_industrializacao`: operações; `valor_industrializacao`: R$; `area_custeio`: ha (deduzida); `area_investimento`: ha (deduzida) |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `CusteioInvestimentoComercialIndustrialSemFiltros` do serviço Olinda `SICOR` v2, **um pedido por mês** de emissão (`$filter=AnoEmissao eq 'AAAA' and MesEmissao eq 'MM'`, `$top=100000`), do ano inteiro. O 500 que o plano de janeiro registrou nesse conjunto vinha de `$top` acima de 100 mil e do `$skip`, que dá 500 em qualquer conjunto do serviço; com o filtro por ano e mês e `$top` até 100.000 o conjunto responde (conferido em 2026-12-25). Um mês com 100 mil linhas ou mais é tratado como resposta truncada e faz a coleta falhar.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`: o carimbo `@AAAAMMDD` do bruto é o dia da coleta que mudou o conteúdo. A cada execução do ano corrente o fetcher refaz os três meses que antecedem o último mês guardado (registros tardios) e troca no arquivo as linhas dessa janela; um ano fechado congela 120 dias depois de 31 de dezembro.
- Os dados começam em 2013-01 (2012 volta vazio). No bruto, cada ano é `sicor-municipio-finalidade/sicor-municipio-finalidade_<AAAA>@<AAAAMMDD>.json`, com o sidecar `.manifest.json`.

## Conteúdo

- Cobertura real em 2026-12-25: 779.222 linhas em 2 arquivo(s) anual(is) (2025 a 2026); o último ano (2026) está em curso.
- Uma linha por recorte (ano, mês, município, programa, subprograma, fonte e atividade) com quantidade e valor das quatro finalidades: custeio, investimento, comercialização e industrialização. Não tem o produto: para o produto use os dois conjuntos `*-municipio-produto`.
- `codigo_municipio_ibge` é nulo em poucas linhas de 2013.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_uf_bcb` | `cdEstado` | texto | Código da UF no BCB, como a fonte publica (sem zero à esquerda). Não é o do IBGE: é o índice das UFs na ordem alfabética das siglas (1 é AC, 24 é RS, 28 é TO; o 9 não aparece nos dados). | — | — |
| `sigla_uf` | `nomeUF` | texto | Sigla da UF do município (a fonte chama de nome, mas traz a sigla). | — | — |
| `codigo_municipio_bcb` | `cdMunicipio` | texto | Código do município no cadastro do BCB (4 ou 5 dígitos, sem zeros à esquerda). Não é o do IBGE; para o IBGE use `codigo_municipio_ibge` (a correspondência é um para um: 5.504 códigos conferidos em 2025 e 2026). | — | — |
| `nome_municipio` | `Municipio` | texto | Nome do município, como a fonte publica (maiúsculas, sem acento). | — | — |
| `ano_emissao` | `AnoEmissao` | inteiro | Ano de emissão (contratação) do crédito. Coincide com a partição ano. | — | — |
| `mes_emissao` | `MesEmissao` | inteiro | Mês de emissão do crédito (1 a 12; a fonte escreve 01 a 12). | — | — |
| `codigo_programa` | `cdPrograma` | texto | Código do programa de crédito rural do SICOR (quatro dígitos, com os zeros à esquerda, como a fonte publica). O nome do programa está no conjunto `ProgramaSubprograma` do SICOR, que este fetcher não coleta. | — | — |
| `codigo_subprograma` | `cdSubPrograma` | texto | Código do subprograma. Mesmo código tem tamanhos diferentes na fonte (`1` e `0056`); mantido como publicado. | — | — |
| `codigo_fonte_recurso` | `cdFonteRecurso` | texto | Código da fonte de recursos do financiamento (por exemplo 0300, 0502), com os zeros à esquerda. | — | — |
| `codigo_atividade` | `Atividade` | texto | Código da atividade financiada, como a fonte publica: 1 e 2 (agrícola e pecuária no SICOR; nos dados, 2 acompanha produtos como bovinos). | — | — |
| `quantidade_custeio` | `QtdCusteio` | inteiro | Número de operações de custeio no recorte. | operações | — |
| `valor_custeio` | `VlCusteio` | decimal | Valor financiado em operações de custeio no recorte. | R$ | — |
| `quantidade_investimento` | `QtdInvestimento` | inteiro | Número de operações de investimento no recorte. | operações | — |
| `valor_investimento` | `VlInvestimento` | decimal | Valor financiado em operações de investimento no recorte. | R$ | — |
| `quantidade_comercializacao` | `QtdComercializacao` | inteiro | Número de operações de comercialização no recorte. | operações | — |
| `valor_comercializacao` | `VlComercializacao` | decimal | Valor financiado em operações de comercialização no recorte. | R$ | — |
| `quantidade_industrializacao` | `QtdIndustrializacao` | inteiro | Número de operações de industrialização no recorte. | operações | — |
| `valor_industrializacao` | `VlIndustrializacao` | decimal | Valor financiado em operações de industrialização no recorte. | R$ | — |
| `codigo_municipio_ibge` | `codMunicIbge` | texto | Código IBGE do município (7 dígitos). Junta com `ibge-referencia/municipios` (`codigo_municipio_ibge`). Nulo em algumas linhas de 2013. | — | — |
| `area_custeio` | `AreaCusteio` | decimal | Área financiada em operações de custeio, no recorte, em hectares (unidade deduzida: a fonte não a declara). | ha (deduzida) | — |
| `area_investimento` | `AreaInvestimento` | decimal | Área financiada em operações de investimento, no recorte, em hectares (unidade deduzida: a fonte não a declara). | ha (deduzida) | — |

## No lake

- Dataset `bcb-microdados/sicor-municipio-finalidade`, particionado por `ano` (de emissão): um Parquet por ano. `ano_emissao` e `mes_emissao` ficam no dado como inteiros; a partição `ano` vem do primeiro.
- O Parquet é tipado pelo contrato de colunas `contratos/sicor-municipio-finalidade.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **Município: dois códigos.** `codigo_municipio_ibge` (7 dígitos) junta direto com `ibge-referencia/municipios` (`codigo_municipio_ibge`). `codigo_municipio_bcb` é o código do cadastro de municípios do BCB (4 ou 5 dígitos, **sem zeros à esquerda**) e não existe no `ibge-referencia`; a correspondência BCB para IBGE sai destes próprios dados (pares `codigo_municipio_bcb` e `codigo_municipio_ibge` de `sicor-custeio-municipio-produto` e `sicor-municipio-finalidade`) e é um para um: 5.504 códigos do BCB, sem ambiguidade, conferidos em 2025 e 2026.
- **Não some este conjunto com os `*-municipio-produto`**: os recortes se sobrepõem (as finalidades custeio e investimento aparecem nos dois).
- **Código de UF é o do BCB, não o do IBGE**: é o índice das UFs na ordem alfabética das siglas (1 é AC, 24 é RS, 28 é TO). Use `sigla_uf` (quando existe) ou o município IBGE para chegar à UF.
- **Os campos de tabela (programa, subprograma, fonte, modalidade, produto, seguro) são códigos sem tabela de nomes aqui.** O SICOR publica os nomes de programa e subprograma em conjuntos que este fetcher não coleta (`ProgramaSubprograma`).
- **O mês é o de emissão (contratação)**, não o de liquidação; registros tardios fazem a série dos últimos meses crescer em coletas seguintes.

## Exemplos

```python
import polars as pl

f = pl.scan_parquet(
    "lake/bcb-microdados/sicor-municipio-finalidade/**/*.parquet",
    hive_partitioning=True,
)
ano = (
    f.group_by("ano_emissao", "codigo_municipio_ibge")
    .agg(pl.col("valor_custeio").sum(), pl.col("valor_investimento").sum())
    .collect()
)
```

## Referências

- Especificação do serviço Olinda `SICOR` v2 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/$metadata
- Os outros 14 conjuntos do serviço (por UF, região, instituição e faixa, sem município) não são coletados.
