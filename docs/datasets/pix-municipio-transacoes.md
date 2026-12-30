---
dataset:
  id: pix-municipio-transacoes
  fonte: bcb-microdados
  titulo: Transações Pix por município
  resumo: Transações Pix liquidadas por município e mês, do lado do pagador e do recebedor, separadas entre pessoas físicas e jurídicas.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/pix
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto pix no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: mensal; o mês corrente também é publicado, ainda incompleto
  cobertura: {inicio: 2020-11, fim: em-curso}
  unidade: um município em um mês
  granularidade: {espacial: município, temporal: mês}
  formato_bruto: JSON da API OData Olinda (Pix_DadosAbertos, função TransacoesPixPorMunicipio), um arquivo por mês
  lake: {estado: convertido, particoes: [ano, mes], chave: [ano, mes, codigo_municipio_ibge], colunas: 18}
  unidades_de_medida:
    valor_pagador_pf: R$
    valor_pagador_pj: R$
    valor_recebedor_pf: R$
    valor_recebedor_pj: R$
    quantidade_pagador_pf: transações
    quantidade_pagador_pj: transações
    quantidade_recebedor_pf: transações
    quantidade_recebedor_pj: transações
    quantidade_pessoas_pagador_pf: pessoas
    quantidade_pessoas_pagador_pj: pessoas
    quantidade_pessoas_recebedor_pf: pessoas
    quantidade_pessoas_recebedor_pj: pessoas
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-07
  versao_fetcher: 0.9.0
---

# Transações Pix por município

## Resumo

Estatística do BCB sobre as transações Pix liquidadas, consolidadas por município. Para cada município e mês, traz o valor e a quantidade de transações e a quantidade de pessoas, separando pagadores e recebedores e pessoas físicas e jurídicas. Serve para medir a adoção e o volume do Pix no território.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/pix-municipio-transacoes` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/pix |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto pix no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal; o mês corrente também é publicado, ainda incompleto |
| Cobertura | 2020-11 a em-curso |
| Unidade (uma linha) | um município em um mês |
| Granularidade | espacial: município; temporal: mês |
| Formato bruto | JSON da API OData Olinda (Pix_DadosAbertos, função TransacoesPixPorMunicipio), um arquivo por mês |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `ano`, `mes`, `codigo_municipio_ibge` |
| Colunas | 18 |
| Unidades de medida | `valor_pagador_pf`: R$; `valor_pagador_pj`: R$; `valor_recebedor_pf`: R$; `valor_recebedor_pj`: R$; `quantidade_pagador_pf`: transações; `quantidade_pagador_pj`: transações; `quantidade_recebedor_pf`: transações; `quantidade_recebedor_pj`: transações; `quantidade_pessoas_pagador_pf`: pessoas; `quantidade_pessoas_pagador_pj`: pessoas; `quantidade_pessoas_recebedor_pf`: pessoas; `quantidade_pessoas_recebedor_pj`: pessoas |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-07 |
| Versão do fetcher | 0.9.0 |

## Origem e coleta

- O fetcher consulta a função OData `TransacoesPixPorMunicipio(DataBase=@DataBase)` do serviço Olinda `Pix_DadosAbertos` v1, um mês por vez, desde 2020-11 (2020-10 vem vazio). O conjunto de entidades sem a função devolve erro 500, por isso a consulta é sempre pela função.
- Antes de baixar, o fetcher tira do fim os meses que a API ainda devolve vazios.
- No bruto, cada mês é `pix-municipio-transacoes/pix-municipio-transacoes_<AAAA-MM>.json`, com a versão de cada coleta registrada à parte.

## Conteúdo

- Uma linha por município e mês: 5.569 a 5.572 linhas por mês, incluindo uma linha `N/D` (`NAO INFORMADO`) sem código de município.
- Cobertura no lake: 73 meses, de 2020-11 a 2026-11, este último ainda incompleto (conferido em 2026-11-07).
- A descrição oficial do recurso é "Transações Pix liquidadas por município e por pessoas físicas (PF) e jurídicas (PJ), considerando a perspectiva do pagador e do recebedor".

## Variáveis

As descrições vêm da especificação Swagger do serviço Olinda `Pix_DadosAbertos`.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_municipio_ibge` | `Municipio_Ibge` | texto | Código do município no IBGE (7 dígitos). Nulo nas linhas que a fonte não atribui a um município. | — | — |
| `nome_municipio` | `Municipio` | texto | Nome do município, como a fonte publica (maiúsculas). | — | — |
| `codigo_uf` | `Estado_Ibge` | texto | Código da UF no IBGE (2 dígitos). Nulo nas linhas que a fonte não atribui a um município. | — | — |
| `nome_uf` | `Estado` | texto | Nome da UF, como a fonte publica (maiúsculas). | — | — |
| `sigla_regiao` | `Sigla_Regiao` | texto | Sigla da região do país: NO, NE, SE, SU ou CO, como a fonte publica (a Norte é NO, a Sul é SU). Nula na linha sem município. | — | — |
| `nome_regiao` | `Regiao` | texto | Nome da região do país, como a fonte publica (maiúsculas). | — | — |
| `valor_pagador_pf` | `VL_PagadorPF` | decimal | Volume financeiro das transações do mês cujo pagador é pessoa física. | R$ | — |
| `quantidade_pagador_pf` | `QT_PagadorPF` | inteiro | Número de transações do mês em que o pagador é pessoa física. | transações | — |
| `valor_pagador_pj` | `VL_PagadorPJ` | decimal | Valor das transações do mês em que o pagador é pessoa jurídica. | R$ | — |
| `quantidade_pagador_pj` | `QT_PagadorPJ` | inteiro | Número de transações do mês em que o pagador é pessoa jurídica. | transações | — |
| `valor_recebedor_pf` | `VL_RecebedorPF` | decimal | Valor das transações do mês em que o recebedor é pessoa física. | R$ | — |
| `quantidade_recebedor_pf` | `QT_RecebedorPF` | inteiro | Número de transações do mês em que o recebedor é pessoa física. | transações | — |
| `valor_recebedor_pj` | `VL_RecebedorPJ` | decimal | Valor das transações do mês em que o recebedor é pessoa jurídica. | R$ | — |
| `quantidade_recebedor_pj` | `QT_RecebedorPJ` | inteiro | Número de transações do mês em que o recebedor é pessoa jurídica. | transações | — |
| `quantidade_pessoas_pagador_pf` | `QT_PES_PagadorPF` | inteiro | Quantidade de pagadores pessoas físicas no mês. A especificação do serviço não diz se a contagem é de pessoas distintas. | pessoas | — |
| `quantidade_pessoas_pagador_pj` | `QT_PES_PagadorPJ` | inteiro | Quantidade de pagadores pessoas jurídicas no mês. A especificação do serviço não diz se a contagem é de pessoas distintas. | pessoas | — |
| `quantidade_pessoas_recebedor_pf` | `QT_PES_RecebedorPF` | inteiro | Quantidade de recebedores pessoas físicas no mês. A especificação do serviço não diz se a contagem é de pessoas distintas. | pessoas | — |
| `quantidade_pessoas_recebedor_pj` | `QT_PES_RecebedorPJ` | inteiro | Quantidade de recebedores pessoas jurídicas no mês. A especificação do serviço não diz se a contagem é de pessoas distintas. | pessoas | — |

## No lake

- Dataset `bcb-microdados/pix-municipio-transacoes`, particionado por `ano` e `mes`; um Parquet por mês.
- O Parquet é tipado pelo contrato de colunas `contratos/pix-municipio-transacoes.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- `AnoMes` vira as partições `ano` e `mes` e sai das colunas; o arquivo precisa ter um único mês.
- Códigos de município e de estado (números no JSON) viram texto com zeros à esquerda (7 e 2 dígitos).
- Valores (`valor_*`) são decimais exatos de 20 dígitos e 2 casas (`decimal(20,2)`; um valor do JSON com mais de 2 casas faz o mês falhar); transações (`quantidade_pagador_*`, `quantidade_recebedor_*`) são inteiros de 64 bits; pessoas (`quantidade_pessoas_*`), de 32 bits.
- Os nomes seguem o contrato, com `PF`/`PJ` no fim (`VL_PagadorPF` vira `valor_pagador_pf`).
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `codigo_ibge` → `codigo_municipio_ibge`, `municipio` → `nome_municipio`, `uf_ibge` → `codigo_uf`, `estado` → `nome_uf`, `regiao` → `nome_regiao`, `vl_pagador_pf` → `valor_pagador_pf`, `vl_pagador_pj` → `valor_pagador_pj`, `vl_recebedor_pf` → `valor_recebedor_pf`, `vl_recebedor_pj` → `valor_recebedor_pj`, `qt_pagador_pf` → `quantidade_pagador_pf`, `qt_pagador_pj` → `quantidade_pagador_pj`, `qt_recebedor_pf` → `quantidade_recebedor_pf`, `qt_recebedor_pj` → `quantidade_recebedor_pj`, `qt_pes_pagador_pf` → `quantidade_pessoas_pagador_pf`, `qt_pes_pagador_pj` → `quantidade_pessoas_pagador_pj`, `qt_pes_recebedor_pf` → `quantidade_pessoas_recebedor_pf`, `qt_pes_recebedor_pj` → `quantidade_pessoas_recebedor_pj`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **O último mês é parcial.** A API publica o mês corrente ainda em andamento. Para séries mensais, descarte o mês corrente ou marque-o como incompleto.
- **Pagador e recebedor são duas perspectivas das mesmas transações**, segundo a descrição oficial. Não some os dois lados como se fossem transações diferentes; para um total, use um lado só.
- **De quem é o município.** A fonte diz apenas que os dados são por município, "considerando a perspectiva do pagador e do recebedor"; ela não detalha, campo a campo, como o município é atribuído.
- **Quantidade de pessoas não se soma entre municípios ou meses.** A especificação não diz se `qt_pes_*` conta pessoas distintas; uma mesma pessoa pode aparecer em mais de um mês.
- **Linha `N/D`.** Em cada mês há uma linha sem código de município (`nome_municipio = N/D`, `nome_regiao = Nao informado`). Filtre `codigo_municipio_ibge` não nulo para análises municipais, ou mantenha-a para totais.

## Exemplos

Transações e valor por UF no último mês completo, pelo lado do pagador:

```python
import polars as pl
from datetime import date

pix = pl.scan_parquet(
    "lake/bcb-microdados/pix-municipio-transacoes/**/*.parquet", hive_partitioning=True
)
mes = pl.col("ano") * 100 + pl.col("mes")
hoje = date.today()
ultimo = (
    pix.select(mes.filter(mes < hoje.year * 100 + hoje.month).max()).collect().item()
)
por_uf = (
    pix.filter((mes == ultimo) & pl.col("codigo_municipio_ibge").is_not_null())
    .group_by("nome_uf")
    .agg(
        (pl.col("quantidade_pagador_pf") + pl.col("quantidade_pagador_pj"))
        .sum()
        .alias("transacoes"),
        (pl.col("valor_pagador_pf") + pl.col("valor_pagador_pj")).sum().alias("valor"),
    )
    .sort("transacoes", descending=True)
    .collect()
)
```

## Referências

- Conjunto "Estatísticas do Pix" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/pix
- Especificação do serviço Olinda `Pix_DadosAbertos` v1 (Swagger): https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/swagger-ui3#/
- Estatísticas do Pix (BCB): https://www.bcb.gov.br/estabilidadefinanceira/estatisticaspix
