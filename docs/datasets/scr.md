---
dataset:
  id: scr
  fonte: bcb-microdados
  titulo: SCR.data — carteira de crédito
  resumo: Carteira de crédito agregada do SCR por mês, UF, segmento, tipo de cliente, ocupação ou CNAE, porte, modalidade, origem e indexador.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://www.bcb.gov.br/estabilidadefinanceira/scrdata
  licenca: "Open Data Commons Open Database License (ODbL), conforme o conjunto scr_data no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: mensal, atualizado no último dia útil do mês com os dados de cerca de 30 dias antes
  cobertura: {inicio: 2012-07, fim: em-curso}
  unidade: soma das operações de crédito de um recorte (data-base, UF, segmento, cliente, ocupação/CNAE, porte, modalidade, submodalidade, origem e indexador)
  granularidade: {espacial: UF, temporal: mês}
  formato_bruto: um ZIP por ano (scrdata_<ano>.zip) com um CSV por mês, separado por ponto e vírgula, UTF-8, vírgula decimal
  lake: {estado: convertido, particoes: [ano, mes], chave: [data_base, sigla_uf, segmento_instituicao, tipo_cliente, cnae_ocupacao, porte, modalidade, submodalidade, origem_recursos, indexador], colunas: 25}
  unidades_de_medida:
    quantidade_operacoes: operações
    valor_a_vencer_ate_90_dias: R$
    valor_a_vencer_de_91_ate_360_dias: R$
    valor_a_vencer_de_361_ate_1080_dias: R$
    valor_a_vencer_de_1081_ate_1800_dias: R$
    valor_a_vencer_de_1801_ate_5400_dias: R$
    valor_a_vencer_acima_de_5400_dias: R$
    valor_carteira_a_vencer: R$
    valor_vencido_de_15_ate_90_dias: R$
    valor_vencido_acima_de_90_dias: R$
    valor_carteira_vencida: R$
    valor_carteira_ativa: R$
    valor_carteira_inadimplencia: R$
    valor_ativo_problematico: R$
  dados_pessoais: nenhum
  eras:
    - {desde: 2016-06, mudanca: "o limite de identificação das operações cai de R$ 1.000 para R$ 200"}
    - {desde: 2025-01, mudanca: "ativo problemático passa a considerar só operações marcadas pelas instituições (característica especial 19)"}
  revisado_em: 2026-11-07
  versao_fetcher: 0.9.0
---

# SCR.data — carteira de crédito

## Resumo

O Sistema de Informações de Créditos (SCR) recebe das instituições financeiras, pelo documento 3040, as operações de crédito acima do limite de identificação. O SCR.data é a publicação mensal do BCB com essa carteira agregada: carteira ativa, carteira vencida, inadimplência e ativo problemático, abertos por UF, segmento da instituição, tipo de cliente, ocupação (pessoa física) ou CNAE (pessoa jurídica), porte, modalidade, submodalidade, origem dos recursos e indexador.

É a base para medir crédito e inadimplência por perfil de tomador e por região. Este dataset segue a versão 2 da publicação (com segmento e submodalidade).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/scr` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://www.bcb.gov.br/estabilidadefinanceira/scrdata |
| Licença | Open Data Commons Open Database License (ODbL), conforme o conjunto scr_data no portal de dados abertos do BCB: http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal, atualizado no último dia útil do mês com os dados de cerca de 30 dias antes |
| Cobertura | 2012-07 a em-curso |
| Unidade (uma linha) | soma das operações de crédito de um recorte (data-base, UF, segmento, cliente, ocupação/CNAE, porte, modalidade, submodalidade, origem e indexador) |
| Granularidade | espacial: UF; temporal: mês |
| Formato bruto | um ZIP por ano (scrdata_<ano>.zip) com um CSV por mês, separado por ponto e vírgula, UTF-8, vírgula decimal |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `data_base`, `sigla_uf`, `segmento_instituicao`, `tipo_cliente`, `cnae_ocupacao`, `porte`, `modalidade`, `submodalidade`, `origem_recursos`, `indexador` |
| Colunas | 25 |
| Unidades de medida | `quantidade_operacoes`: operações; `valor_a_vencer_ate_90_dias`: R$; `valor_a_vencer_de_91_ate_360_dias`: R$; `valor_a_vencer_de_361_ate_1080_dias`: R$; `valor_a_vencer_de_1081_ate_1800_dias`: R$; `valor_a_vencer_de_1801_ate_5400_dias`: R$; `valor_a_vencer_acima_de_5400_dias`: R$; `valor_carteira_a_vencer`: R$; `valor_vencido_de_15_ate_90_dias`: R$; `valor_vencido_acima_de_90_dias`: R$; `valor_carteira_vencida`: R$; `valor_carteira_ativa`: R$; `valor_carteira_inadimplencia`: R$; `valor_ativo_problematico`: R$ |
| Dados pessoais | nenhum |
| Eras | 2016-06: o limite de identificação das operações cai de R$ 1.000 para R$ 200; 2025-01: ativo problemático passa a considerar só operações marcadas pelas instituições (característica especial 19) |
| Revisado em | 2026-11-07 |
| Versão do fetcher | 0.9.0 |

## Origem e coleta

- Não há listagem dos arquivos: o fetcher testa, ano a ano desde 2012, se `https://www.bcb.gov.br/pda/desig/scrdata_<ano>.zip` existe, incluindo o ano seguinte (que passa a existir quando o BCB publica o primeiro mês).
- Cada ZIP anual traz um CSV por mês. O ZIP do ano corrente é republicado a cada mês, e o fetcher guarda cada versão com a data da coleta (`scr/scr_<ano>@<AAAAMMDD>.zip`). O lake converte a versão mais recente.

## Conteúdo

- Uma linha por combinação de recortes em um mês, com o número de operações e os valores por faixa de vencimento.
- Cobertura no lake: 170 meses contínuos, de 2012-07 a 2026-08 (conferido em 2026-11-07); 43,4 milhões de linhas. A metodologia do BCB fala em dados desde 2012-06, mas os arquivos começam em 2012-07.
- Segundo a metodologia, entram as operações cursadas no país acima do limite de identificação do SCR, informadas por todas as entidades sujeitas ao documento 3040. Não entram saldos de dependências ou controladas no exterior.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_base` | `data_base` | data | Data-base da posição: o último dia do mês de referência (AAAA-MM-DD). Coincide com as partições ano e mes. | — | — |
| `sigla_uf` | `uf` | texto | Sigla da UF do CEP de residência do cliente (pessoa física) ou da sede (pessoa jurídica). | — | — |
| `segmento_instituicao` | `segmento` | texto | Segmento da instituição financeira que concedeu o crédito (Banco, Cooperativa, Financeira, Fintech, Desenvolvimento/Fomento, Instituição de pagamento, Arrendamento, Outros). | — | — |
| `tipo_cliente` | `cliente` | texto | Tipo de cliente: PF (pessoa física) ou PJ (pessoa jurídica). | — | — |
| `cnae_ocupacao` | `cnae_ocupacao` | texto | Para pessoa física, a natureza da ocupação; para pessoa jurídica, a seção (primeiro nível) da CNAE, por extenso. Mistura duas classificações: filtre tipo_cliente antes de agrupar. | — | — |
| `porte` | `porte` | texto | Faixa de rendimento do cliente (pessoa física) ou porte da empresa (pessoa jurídica), por extenso; Indisponível quando a fonte não informa. | — | — |
| `modalidade` | `modalidade` | texto | Modalidade da operação de crédito (anexo 3 do leiaute do documento 3040), por extenso. | — | — |
| `submodalidade` | `submodalidade` | texto | Submodalidade da operação de crédito (anexo 3 do leiaute do documento 3040), por extenso. | — | — |
| `origem_recursos` | `origem` | texto | Origem dos recursos da operação: com ou sem destinação específica. | — | — |
| `indexador` | `indexador` | texto | Indexador da operação (Prefixado, Pós-fixado, Flutuantes, Índices de preços, TCR/TRFC, Outros indexadores). | — | — |
| `quantidade_operacoes` | `numero_de_operacoes` | inteiro | Número de operações do recorte. Nulo quando a fonte traz -1 (sigilo estatístico); nesse caso em_sigilo é verdadeiro. | operações | — |
| `em_sigilo` | `em_sigilo` | lógico | Verdadeiro quando a fonte trouxe -1 no número de operações do recorte (sigilo estatístico). Coluna derivada pelo conversor: não existe no CSV. | — | — |
| `valor_a_vencer_ate_90_dias` | `a_vencer_ate_90_dias` | decimal | Valor dos créditos a vencer em até 90 dias. | R$ | — |
| `valor_a_vencer_de_91_ate_360_dias` | `a_vencer_de_91_ate_360_dias` | decimal | Valor dos créditos a vencer de 91 a 360 dias. | R$ | — |
| `valor_a_vencer_de_361_ate_1080_dias` | `a_vencer_de_361_ate_1080_dias` | decimal | Valor dos créditos a vencer de 361 a 1.080 dias. | R$ | — |
| `valor_a_vencer_de_1081_ate_1800_dias` | `a_vencer_de_1081_ate_1800_dias` | decimal | Valor dos créditos a vencer de 1.081 a 1.800 dias. | R$ | — |
| `valor_a_vencer_de_1801_ate_5400_dias` | `a_vencer_de_1801_ate_5400_dias` | decimal | Valor dos créditos a vencer de 1.801 a 5.400 dias. | R$ | — |
| `valor_a_vencer_acima_de_5400_dias` | `a_vencer_acima_de_5400_dias` | decimal | Valor dos créditos a vencer acima de 5.400 dias. | R$ | — |
| `valor_carteira_a_vencer` | `carteira_a_vencer` | decimal | Soma das faixas a vencer. | R$ | — |
| `valor_vencido_de_15_ate_90_dias` | `vencido_de_15_ate_90_dias` | decimal | Valor dos créditos vencidos de 15 a 90 dias. | R$ | — |
| `valor_vencido_acima_de_90_dias` | `vencido_acima_de_90_dias` | decimal | Valor dos créditos vencidos há mais de 90 dias. | R$ | — |
| `valor_carteira_vencida` | `carteira_vencida` | decimal | Soma das faixas vencidas. | R$ | — |
| `valor_carteira_ativa` | `carteira_ativa` | decimal | Carteira a vencer mais carteira vencida. | R$ | — |
| `valor_carteira_inadimplencia` | `carteira_inadimplencia` | decimal | Saldo das operações com alguma parcela vencida há mais de 90 dias. | R$ | — |
| `valor_ativo_problematico` | `ativo_problematico` | decimal | Saldo das operações classificadas como ativo problemático (definição do BCB, que muda em 2025-01). | R$ | — |

## No lake

- Dataset `bcb-microdados/scr`, particionado por `ano` e `mes`; um Parquet por CSV mensal.
- O Parquet é tipado pelo contrato de colunas `contratos/scr.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- `data_base` é data (o último dia do mês, como a fonte); `quantidade_operacoes` é inteiro de 32 bits; os valores em reais (`valor_*`) são decimais exatos de 18 dígitos e 2 casas (`decimal(18,2)`); o resto é texto.
- `quantidade_operacoes = -1` vira nulo (sentinela do contrato), e a coluna `em_sigilo` marca essas linhas. `em_sigilo` é derivada pelo conversor e não existe no CSV.
- O SCR guarda `data_base` como o último dia do mês, e o ESTBAN e o COSIF usam `competencia` (o primeiro dia do mês); para cruzar, use as partições `ano` e `mes`.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `uf` → `sigla_uf`, `segmento` → `segmento_instituicao`, `cliente` → `tipo_cliente`, `origem` → `origem_recursos`, `numero_de_operacoes` → `quantidade_operacoes`, `sigilo` → `em_sigilo`, `a_vencer_ate_90_dias` → `valor_a_vencer_ate_90_dias`, `a_vencer_de_91_ate_360_dias` → `valor_a_vencer_de_91_ate_360_dias`, `a_vencer_de_361_ate_1080_dias` → `valor_a_vencer_de_361_ate_1080_dias`, `a_vencer_de_1081_ate_1800_dias` → `valor_a_vencer_de_1081_ate_1800_dias`, `a_vencer_de_1801_ate_5400_dias` → `valor_a_vencer_de_1801_ate_5400_dias`, `a_vencer_acima_de_5400_dias` → `valor_a_vencer_acima_de_5400_dias`, `carteira_a_vencer` → `valor_carteira_a_vencer`, `vencido_de_15_ate_90_dias` → `valor_vencido_de_15_ate_90_dias`, `vencido_acima_de_90_dias` → `valor_vencido_acima_de_90_dias`, `carteira_vencida` → `valor_carteira_vencida`, `carteira_ativa` → `valor_carteira_ativa`, `carteira_inadimplencia` → `valor_carteira_inadimplencia`, `ativo_problematico` → `valor_ativo_problematico`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Taxas, não somas de taxas.** Inadimplência e ativo problemático são saldos; a taxa é `valor_carteira_inadimplencia / valor_carteira_ativa` calculada depois de somar os recortes. Não faça média de taxas por linha.
- **Ativo problemático muda em 2025-01.** Até 2024-12 inclui as reestruturações estimadas pelo BCB; desde 2025-01 só as operações marcadas pelas instituições. A série tem quebra.
- **Limite de identificação.** Até 2016-05 entram operações acima de R$ 1.000; desde 2016-06, acima de R$ 200.
- **Número de operações omitido.** Em cerca de 27% das linhas de uma amostra (conferido em 2026-11-07) a fonte traz `-1` no número de operações; no lake ele fica nulo e `em_sigilo` é verdadeiro. Somas de `quantidade_operacoes` subestimam o total.
- **Não é a estatística oficial de crédito.** O BCB avisa que o SCR.data pode divergir de outras publicações, que usam documentos agregados. Para totais consolidados, o BCB indica a Nota para a Imprensa de estatísticas monetárias e de crédito e o SGS.
- **`cnae_ocupacao` mistura duas classificações**: ocupação para PF e seção da CNAE para PJ. Filtre `tipo_cliente` antes de agrupar.
- **Valores nominais**, sem correção monetária.

## Exemplos

Taxa de inadimplência por tipo de cliente, mês a mês:

```python
import polars as pl

scr = pl.scan_parquet("lake/bcb-microdados/scr/**/*.parquet", hive_partitioning=True)
inad = (
    scr.group_by("ano", "mes", "tipo_cliente")
    .agg(
        pl.col("valor_carteira_ativa").sum(),
        pl.col("valor_carteira_inadimplencia").sum(),
    )
    .with_columns(
        (pl.col("valor_carteira_inadimplencia") / pl.col("valor_carteira_ativa")).alias(
            "taxa"
        )
    )
    .sort("ano", "mes", "tipo_cliente")
    .collect()
)
```

## Referências

- SCR.data (BCB): https://www.bcb.gov.br/estabilidadefinanceira/scrdata
- Metodologia do SCR.data, versão 2: https://www.bcb.gov.br/pda/desig/metodologia_versao2.pdf
- Conjunto "SCR.data" no portal de dados abertos do BCB: https://dadosabertos.bcb.gov.br/dataset/scr_data
- Leiaute do documento 3040 (anexos de modalidade, cliente, porte, origem e indexador): https://www.bcb.gov.br/estabilidadefinanceira/scrdoc3040
