---
dataset:
  id: scr-sub-regiao
  fonte: bcb-microdados
  titulo: SCR por sub-região
  resumo: Carteira de crédito do SCR por mês, UF, sub-região (dois primeiros dígitos do CEP), tipo de cliente, modalidade e classe de risco.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://dadosabertos.bcb.gov.br/dataset/scr-por-sub-regiao
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto scr-por-sub-regiao no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: mensal
  cobertura: {inicio: 2006-01, fim: em-curso}
  unidade: carteira de um recorte (sub-região, tipo de cliente, modalidade e classe de risco) em um mês
  granularidade: {espacial: sub-região (dois primeiros dígitos do CEP de residência do cliente), temporal: mês}
  formato_bruto: JSON da API OData Olinda (scr_sub_regiao, função scr_sub_regiao), um arquivo por mês
  lake: {estado: convertido, particoes: [ano, mes], chave: [ano, mes, sigla_uf, codigo_sub_regiao, tipo_cliente, modalidade, risco], colunas: 14}
  unidades_de_medida:
    quantidade_operacoes: operações
    valor_carteira: R$ mil
    valor_a_vencer_ate_90_dias: R$ mil
    valor_a_vencer_de_91_a_360_dias: R$ mil
    valor_a_vencer_de_361_a_1080_dias: R$ mil
    valor_a_vencer_de_1081_a_1800_dias: R$ mil
    valor_a_vencer_de_1801_a_5400_dias: R$ mil
    valor_a_vencer_acima_de_5400_dias: R$ mil
    valor_vencido_acima_de_15_dias: R$ mil
  dados_pessoais: nenhum
  eras:
    - {desde: 2016-06, mudanca: "o limite de identificação das operações do SCR cai de R$ 1.000 para R$ 200"}
    - {desde: 2025-01, mudanca: "a classe de risco deixa de ser publicada (coluna risco vazia)"}
    - {desde: 2026-01, mudanca: "a classe de risco volta preenchida com N/D"}
  revisado_em: 2026-11-07
  versao_fetcher: 0.9.0
---

# SCR por sub-região

## Resumo

Publicação do BCB com a carteira de crédito do Sistema de Informações de Créditos (SCR) aberta por sub-região, isto é, pelos dois primeiros dígitos do CEP de residência do cliente, além de UF, tipo de cliente, modalidade e classe de risco. Começa em 2006, seis anos antes do [SCR.data](scr.md), e tem um recorte geográfico mais fino que a UF.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/scr-sub-regiao` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://dadosabertos.bcb.gov.br/dataset/scr-por-sub-regiao |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto scr-por-sub-regiao no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal |
| Cobertura | 2006-01 a em-curso |
| Unidade (uma linha) | carteira de um recorte (sub-região, tipo de cliente, modalidade e classe de risco) em um mês |
| Granularidade | espacial: sub-região (dois primeiros dígitos do CEP de residência do cliente); temporal: mês |
| Formato bruto | JSON da API OData Olinda (scr_sub_regiao, função scr_sub_regiao), um arquivo por mês |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `ano`, `mes`, `sigla_uf`, `codigo_sub_regiao`, `tipo_cliente`, `modalidade`, `risco` |
| Colunas | 14 |
| Unidades de medida | `quantidade_operacoes`: operações; `valor_carteira`: R$ mil; `valor_a_vencer_ate_90_dias`: R$ mil; `valor_a_vencer_de_91_a_360_dias`: R$ mil; `valor_a_vencer_de_361_a_1080_dias`: R$ mil; `valor_a_vencer_de_1081_a_1800_dias`: R$ mil; `valor_a_vencer_de_1801_a_5400_dias`: R$ mil; `valor_a_vencer_acima_de_5400_dias`: R$ mil; `valor_vencido_acima_de_15_dias`: R$ mil |
| Dados pessoais | nenhum |
| Eras | 2016-06: o limite de identificação das operações do SCR cai de R$ 1.000 para R$ 200; 2025-01: a classe de risco deixa de ser publicada (coluna risco vazia); 2026-01: a classe de risco volta preenchida com N/D |
| Revisado em | 2026-11-07 |
| Versão do fetcher | 0.9.0 |

## Origem e coleta

- O fetcher consulta a função OData `scr_sub_regiao(DataBase=@DataBase)` do serviço Olinda `scr_sub_regiao` v1, um mês por vez, desde 2006-01 (2005-01 vem vazio). Antes de baixar, tira do fim os meses que a API ainda devolve vazios.
- No bruto, cada mês é `scr-sub-regiao/scr-sub-regiao_<AAAA-MM>.json`.

## Conteúdo

- Uma linha por recorte em um mês: de 1,6 mil a 4,7 mil linhas por mês nas amostras conferidas.
- Cobertura no lake: 249 meses, de 2006-01 a 2026-09 (conferido em 2026-11-07).
- 100 sub-regiões (dois dígitos) e 14 modalidades. Parte das modalidades só existe para PF ou para PJ.
- Segundo o BCB, a base é o documento 3040, com as operações acima de R$ 200 (o limite era R$ 1.000 até 2016-05). Quando o número de operações de uma modalidade numa sub-região é muito baixo, ela é agrupada em `Não Identificado`.

## Variáveis

As descrições vêm da especificação Swagger do serviço Olinda `scr_sub_regiao`.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `tipo_cliente` | `CLIENTE` | texto | Tipo de cliente: PF (pessoa física) ou PJ (pessoa jurídica). | — | — |
| `sigla_uf` | `ESTADO` | texto | Sigla da UF da sub-região. | — | — |
| `codigo_sub_regiao` | `SUB_REGIAO` | texto | Sub-região: os dois primeiros dígitos do CEP de residência do cliente (00 a 99), como texto com zero à esquerda. | — | — |
| `modalidade` | `MODALIDADE` | texto | Modalidade da operação de crédito, por extenso. | — | — |
| `risco` | `RISCO` | texto | Classificação de risco da operação (Resolução nº 2.682/1999): AA-C ou D-H até 2024-12; nula nos meses de 2025, em que a fonte não a traz; N/D desde 2026-01. O N/D é o texto da fonte e se mantém. | — | — |
| `quantidade_operacoes` | `OPERACOES` | inteiro | Número de operações do recorte. Cinco linhas de 2012-01 a 2012-04 (UF NI, modalidade Não Identificado) trazem valor negativo, como o estouro de um inteiro de 32 bits na fonte (por exemplo -1835607862 no lugar de 2459359434); o lake as espelha, sem corrigir. | operações | — |
| `valor_carteira` | `CARTEIRA` | decimal | Valor da carteira ativa do recorte. | R$ mil | — |
| `valor_a_vencer_ate_90_dias` | `A_VENCER_ATE_90_DIAS` | decimal | Valor dos créditos a vencer em até 90 dias. | R$ mil | — |
| `valor_a_vencer_de_91_a_360_dias` | `A_VENCER_DE_91_A_360_DIAS` | decimal | Valor dos créditos a vencer de 91 a 360 dias. | R$ mil | — |
| `valor_a_vencer_de_361_a_1080_dias` | `A_VENCER_DE_361_A_1080_DIAS` | decimal | Valor dos créditos a vencer de 361 a 1.080 dias. | R$ mil | — |
| `valor_a_vencer_de_1081_a_1800_dias` | `A_VENCER_DE_1081_A_1800_DIAS` | decimal | Valor dos créditos a vencer de 1.081 a 1.800 dias. | R$ mil | — |
| `valor_a_vencer_de_1801_a_5400_dias` | `A_VENCER_DE_1801_A_5400_DIAS` | decimal | Valor dos créditos a vencer de 1.801 a 5.400 dias. | R$ mil | — |
| `valor_a_vencer_acima_de_5400_dias` | `A_VENCER_ACIMA_DE_5400_DIAS` | decimal | Valor dos créditos a vencer acima de 5.400 dias. | R$ mil | — |
| `valor_vencido_acima_de_15_dias` | `VENCIDO_ACIMA_DE_15_DIAS` | decimal | Valor dos créditos vencidos há mais de 15 dias (não é a medida de inadimplência do scr, que usa 90 dias). | R$ mil | — |

## No lake

- Dataset `bcb-microdados/scr-sub-regiao`, particionado por `ano` e `mes`; um Parquet por mês.
- O Parquet é tipado pelo contrato de colunas `contratos/scr-sub-regiao.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- `DATA_BASE` vira as partições `ano` e `mes` e sai das colunas; o arquivo precisa ter um único mês.
- `codigo_sub_regiao` é texto (preserva o zero à esquerda); valores (`valor_*`, em R$ mil) são decimais exatos de 20 dígitos e 2 casas; `quantidade_operacoes` é inteiro de 64 bits (um valor perto de 2 bilhões já aparece na fonte).
- Nos meses de 2025, em que a fonte não traz classe de risco, a coluna `risco` é toda nula; o Parquet a grava como texto (o tipo do contrato), nunca como tipo nulo. Desde 2026-01 a fonte traz o texto `N/D`, que se mantém.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `cliente` → `tipo_cliente`, `estado` → `sigla_uf`, `sub_regiao` → `codigo_sub_regiao`, `operacoes` → `quantidade_operacoes`, `carteira` → `valor_carteira`, `a_vencer_ate_90_dias` → `valor_a_vencer_ate_90_dias`, `a_vencer_de_91_a_360_dias` → `valor_a_vencer_de_91_a_360_dias`, `a_vencer_de_361_a_1080_dias` → `valor_a_vencer_de_361_a_1080_dias`, `a_vencer_de_1081_a_1800_dias` → `valor_a_vencer_de_1081_a_1800_dias`, `a_vencer_de_1801_a_5400_dias` → `valor_a_vencer_de_1801_a_5400_dias`, `a_vencer_acima_de_5400_dias` → `valor_a_vencer_acima_de_5400_dias`, `vencido_acima_de_15_dias` → `valor_vencido_acima_de_15_dias`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Valores em milhares de reais.** O SCR.data está em reais; este dataset está em R$ mil. Dividindo os valores daqui por 1 milhão chega-se a R$ bilhões, e os totais por tipo de cliente ficam entre 0,89 e 1,01 do SCR.data no mesmo mês (conferido em 2026-11-07, em 2012-07 e 2026-07/08).
- **Operações negativas na fonte.** Cinco linhas de 2012-01 a 2012-04 (`sigla_uf` `NI`, modalidade `Não Identificado`) trazem `quantidade_operacoes` negativo (por exemplo -1.835.607.862): o inteiro de 32 bits da fonte estourou, e o valor certo seria o negativo mais 2^32. O lake as espelha como a fonte as publica.
- **Vencido acima de 15 dias**, não de 90: não é a mesma medida da inadimplência do SCR.data.
- **Classe de risco com quebra.** `AA-C` e `D-H` existem até 2024-12; em 2025 a coluna vem vazia; desde 2026-01 vem `N/D`. Séries por risco terminam em 2024.
- **`Não Identificado`** agrupa as modalidades com poucas operações numa sub-região; a soma por modalidade não é o total da modalidade no sistema financeiro.
- **Sub-região não é município.** São os dois primeiros dígitos do CEP de residência do cliente; uma sub-região pode atravessar fronteiras de município e, em alguns casos, de UF.
- **Divergência com outras publicações.** O BCB avisa que estes dados podem divergir dos de outras publicações e dos demonstrativos contábeis.

## Exemplos

Carteira de pessoa física por sub-região em um mês, em R$ bilhões:

```python
import polars as pl

sub = pl.scan_parquet(
    "lake/bcb-microdados/scr-sub-regiao/**/*.parquet", hive_partitioning=True
)
pf = (
    sub.filter(
        (pl.col("ano") == 2026)
        & (pl.col("mes") == 6)
        & (pl.col("tipo_cliente") == "PF")
    )
    .group_by("codigo_sub_regiao")
    .agg(
        (pl.col("valor_carteira").cast(pl.Float64).sum() / 1e6).alias("carteira_bi")
    )  # R$ mil -> R$ bi
    .sort("carteira_bi", descending=True)
    .collect()
)
```

## Referências

- Conjunto "SCR por sub-região" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/scr-por-sub-regiao
- Especificação do serviço Olinda `scr_sub_regiao` v1: https://olinda.bcb.gov.br/olinda/servico/scr_sub_regiao/versao/v1/documentacao
- Metodologia do SCR.data (limite de identificação): https://www.bcb.gov.br/pda/desig/metodologia_versao2.pdf
