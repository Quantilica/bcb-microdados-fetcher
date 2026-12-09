# Banco Central do Brasil — microdados (`bcb-microdados`)

O `bcb-microdados-fetcher` coleta conjuntos de dados abertos do Banco Central do Brasil (BCB) sobre o sistema financeiro e a economia e os converte para o lake em Parquet particionado: seis do sistema financeiro (o plano contábil das instituições, o Sistema de Informações de Créditos (SCR) e o Pix), as expectativas de mercado do relatório Focus (13 conjuntos) e as taxas de juros por instituição (4 conjuntos).

| Dataset | O que é | Origem | Período | Página |
|---|---|---|---|---|
| `cosif` | Balancetes e balanços patrimoniais das instituições e conglomerados, conta a conta | Arquivos do Cosif no site do BCB | 1988-07 em diante | [cosif](datasets/cosif.md) |
| `estban_municipio` | Estatística Bancária Mensal (ESTBAN): saldos por verbete, instituição e município | Arquivos da ESTBAN no site do BCB | 1988-07 em diante | [estban_municipio](datasets/estban_municipio.md) |
| `estban_agencia` | ESTBAN por agência | Arquivos da ESTBAN no site do BCB | 1988-07 em diante | [estban_agencia](datasets/estban_agencia.md) |
| `scr` | SCR.data: carteira de crédito agregada por UF, segmento, cliente, modalidade e outros recortes | ZIP anual do SCR.data | 2012-07 em diante | [scr](datasets/scr.md) |
| `scr_sub_regiao` | Carteira de crédito do SCR por sub-região (dois primeiros dígitos do CEP) e classe de risco | API Olinda | 2006-01 em diante | [scr_sub_regiao](datasets/scr_sub_regiao.md) |
| `pix_municipio_transacoes` | Transações Pix liquidadas por município, do lado do pagador e do recebedor | API Olinda | 2020-11 em diante | [pix_municipio_transacoes](datasets/pix_municipio_transacoes.md) |
| `expectativas_mensais` | Focus: expectativas de mercado mensais (inflação, câmbio, produção e desocupação) | API Olinda | 2000-01 em diante | [expectativas_mensais](datasets/expectativas_mensais.md) |
| `expectativas_anuais` | Focus: expectativas anuais (inflação, PIB, câmbio, contas externas e fiscais) | API Olinda | 1999-04 em diante | [expectativas_anuais](datasets/expectativas_anuais.md) |
| `expectativas_trimestrais` | Focus: expectativas trimestrais (PIB, IPCA, câmbio e desocupação) | API Olinda | 2001-11 em diante | [expectativas_trimestrais](datasets/expectativas_trimestrais.md) |
| `expectativas_selic` | Focus: Selic esperada por reunião do Copom | API Olinda | 2004-11 em diante | [expectativas_selic](datasets/expectativas_selic.md) |
| `expectativas_inflacao_12_meses` | Focus: inflação esperada nos próximos 12 meses | API Olinda | 2001-11 em diante | [expectativas_inflacao_12_meses](datasets/expectativas_inflacao_12_meses.md) |
| `expectativas_inflacao_24_meses` | Focus: inflação esperada do 13º ao 24º mês | API Olinda | 2021-03 em diante | [expectativas_inflacao_24_meses](datasets/expectativas_inflacao_24_meses.md) |
| `expectativas_top5_mensais` | Focus Top 5: expectativas mensais | API Olinda | 2001-11 em diante | [expectativas_top5_mensais](datasets/expectativas_top5_mensais.md) |
| `expectativas_top5_anuais` | Focus Top 5: expectativas anuais | API Olinda | 2001-11 em diante | [expectativas_top5_anuais](datasets/expectativas_top5_anuais.md) |
| `expectativas_top5_trimestrais` | Focus Top 5: expectativas trimestrais | API Olinda | 2021-09 em diante | [expectativas_top5_trimestrais](datasets/expectativas_top5_trimestrais.md) |
| `expectativas_top5_selic` | Focus Top 5: Selic esperada por reunião | API Olinda | 2004-11 em diante | [expectativas_top5_selic](datasets/expectativas_top5_selic.md) |
| `expectativas_top5_inflacao_12_meses` | Focus Top 5: inflação esperada nos próximos 12 meses | API Olinda | 2001-11 em diante | [expectativas_top5_inflacao_12_meses](datasets/expectativas_top5_inflacao_12_meses.md) |
| `expectativas_top5_inflacao_24_meses` | Focus Top 5: inflação esperada do 13º ao 24º mês | API Olinda | 2021-03 em diante | [expectativas_top5_inflacao_24_meses](datasets/expectativas_top5_inflacao_24_meses.md) |
| `expectativas_datas_referencia` | Focus: datas de referência dos rankings Top 5 (dimensão) | API Olinda | — | [expectativas_datas_referencia](datasets/expectativas_datas_referencia.md) |
| `juros_mensal` | Taxas de juros: ranking mensal por instituição (financiamento imobiliário) | API Olinda | 2012-01 em diante | [juros_mensal](datasets/juros_mensal.md) |
| `juros_diaria` | Taxas de juros: ranking diário por instituição, em janelas de 5 dias úteis | API Olinda | 2012-01 em diante | [juros_diaria](datasets/juros_diaria.md) |
| `juros_parametros_consulta` | Taxas de juros: segmentos e modalidades (dimensão) | API Olinda | — | [juros_parametros_consulta](datasets/juros_parametros_consulta.md) |
| `juros_consulta_datas` | Taxas de juros: janelas de datas disponíveis (dimensão) | API Olinda | 2012-01 em diante | [juros_consulta_datas](datasets/juros_consulta_datas.md) |

## Como o BCB publica

- **Cosif e ESTBAN** saem como arquivos ZIP com CSV, listados por uma API interna do site do BCB. Desde o Comunicado 44.132/2025, as datas-base de cada trimestre são publicadas de uma vez: janeiro a março em 31 de maio, abril a junho em 31 de agosto, julho a setembro em 30 de novembro e outubro a dezembro em 31 de março do ano seguinte. Cada publicação da ESTBAN reabrange os últimos seis meses.
- **SCR.data** sai como um ZIP por ano (`scrdata_<ano>.zip`) com um CSV por mês, atualizado no último dia útil de cada mês, com os dados do mês encerrado há cerca de 30 dias.
- **SCR por sub-região e Pix** saem pela API OData Olinda, um mês por consulta. O Pix publica também o mês corrente, ainda incompleto.
- **Focus (expectativas de mercado) e taxas de juros** saem pelos conjuntos de entidades do Olinda (`Expectativas` v1 e `taxaJuros` v2), que a API serve por consulta, sem `ETag`, sem `Last-Modified` e sem `HEAD`. O fetcher pagina por intervalo da data (nunca por `$skip`, que fica lento em deslocamentos altos), guarda um arquivo por conjunto e ano e, a cada execução, rebaixa só os 14 dias que antecedem a última data guardada, para pegar revisões. As estatísticas do Focus são de todo dia útil (o relatório sai às segundas-feiras); as taxas de juros saem em janelas de 5 dias úteis.

O fetcher guarda cada versão baixada com a data de coleta no nome (`<arquivo>@AAAAMMDD`). O lake converte a versão mais recente de cada arquivo. Os arquivos do Olinda por conjunto e ano (Focus e taxas de juros) têm nome estável, sem carimbo: o arquivo do ano corrente é reescrito no lugar.

## Como os conjuntos se relacionam

- **Cosif × ESTBAN.** A ESTBAN é um subsistema do Cosif: cada verbete agrega contas do balancete 4010, aberto por município (ou agência). Os totais por instituição deveriam se aproximar, mas não coincidem; veja os cuidados de uso da [ESTBAN por município](datasets/estban_municipio.md).
- **SCR.data × SCR por sub-região.** As duas bases vêm do documento 3040 (SCR). O SCR.data detalha mais recortes e está em reais; o SCR por sub-região está em **milhares de reais** e abre por CEP e classe de risco. Os totais por tipo de cliente ficam entre 0,89 e 1,01 um do outro.
- **Focus × Focus Top 5.** Os conjuntos `expectativas_top5_*` repetem os indicadores dos conjuntos completos, mas só com o grupo Top 5, por horizonte (`tipo_calculo`); não se somam nem se comparam sem filtrar a mesma data e o mesmo período. A dimensão `expectativas_datas_referencia` traz as datas de referência desses rankings.
- **`juros_mensal` × `juros_diaria`.** As seis modalidades de financiamento imobiliário aparecem nos dois, com os mesmos números (a consulta unificada do BCB inclui as modalidades mensais): use um ou outro, não os dois juntos.
- **SCR × Cosif.** O SCR conta operações acima do limite de identificação (R$ 1.000 até maio de 2016, R$ 200 depois); o Cosif traz o saldo contábil inteiro. O BCB avisa que os totais podem divergir.

## Quebras que valem para mais de um conjunto

| Desde | Mudança | Afeta |
|---|---|---|
| até 1988-12 | Valores em cruzado (Cz$) | `cosif`, `estban_*` |
| 1989-01 | Cruzado novo (NCz$) | `cosif`, `estban_*` |
| 1990-03 | Cruzeiro (Cr$) | `cosif`, `estban_*` |
| 1993-08 | Cruzeiro real (CR$) | `cosif`, `estban_*` |
| 1994-07 | Real (R$) | `cosif`, `estban_*` |
| 2016-06 | Limite de identificação do SCR cai de R$ 1.000 para R$ 200 | `scr`, `scr_sub_regiao` |
| 2025-01 | Novo plano de contas Cosif (contas de 10 dígitos) | `cosif` |
| 2025-01 | Ativo problemático passa a considerar só operações marcadas pelas instituições (característica especial 19) | `scr` |

Os valores do Cosif e da ESTBAN estão sempre na moeda da data-base, sem conversão nem correção monetária; a coluna `moeda` de cada linha diz qual é.
