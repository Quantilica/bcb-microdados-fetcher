# Banco Central do Brasil — microdados (`bcb-microdados`)

O `bcb-microdados-fetcher` coleta conjuntos de dados abertos do Banco Central do Brasil (BCB) sobre o sistema financeiro e a economia e os converte para o lake em Parquet particionado: seis do sistema financeiro (o plano contábil das instituições, o Sistema de Informações de Créditos (SCR) e o Pix), as expectativas de mercado do relatório Focus (13 conjuntos), as taxas de juros por instituição (4 conjuntos), o retrato diário das agências bancárias, as estatísticas de meios de pagamento (12 conjuntos) e o crédito rural por município do SICOR (3 conjuntos).

| Dataset | O que é | Origem | Período | Página |
|---|---|---|---|---|
| `cosif` | Balancetes e balanços patrimoniais das instituições e conglomerados, conta a conta | Arquivos do Cosif no site do BCB | 1988-07 em diante | [cosif](datasets/cosif.md) |
| `estban-municipio` | Estatística Bancária Mensal (ESTBAN): saldos por verbete, instituição e município | Arquivos da ESTBAN no site do BCB | 1988-07 em diante | [estban-municipio](datasets/estban-municipio.md) |
| `estban-agencia` | ESTBAN por agência | Arquivos da ESTBAN no site do BCB | 1988-07 em diante | [estban-agencia](datasets/estban-agencia.md) |
| `scr` | SCR.data: carteira de crédito agregada por UF, segmento, cliente, modalidade e outros recortes | ZIP anual do SCR.data | 2012-07 em diante | [scr](datasets/scr.md) |
| `scr-sub-regiao` | Carteira de crédito do SCR por sub-região (dois primeiros dígitos do CEP) e classe de risco | API Olinda | 2006-01 em diante | [scr-sub-regiao](datasets/scr-sub-regiao.md) |
| `pix-municipio-transacoes` | Transações Pix liquidadas por município, do lado do pagador e do recebedor | API Olinda | 2020-11 em diante | [pix-municipio-transacoes](datasets/pix-municipio-transacoes.md) |
| `expectativas-mensais` | Focus: expectativas de mercado mensais (inflação, câmbio, produção e desocupação) | API Olinda | 2000-01 em diante | [expectativas-mensais](datasets/expectativas-mensais.md) |
| `expectativas-anuais` | Focus: expectativas anuais (inflação, PIB, câmbio, contas externas e fiscais) | API Olinda | 1999-04 em diante | [expectativas-anuais](datasets/expectativas-anuais.md) |
| `expectativas-trimestrais` | Focus: expectativas trimestrais (PIB, IPCA, câmbio e desocupação) | API Olinda | 2001-11 em diante | [expectativas-trimestrais](datasets/expectativas-trimestrais.md) |
| `expectativas-selic` | Focus: Selic esperada por reunião do Copom | API Olinda | 2004-11 em diante | [expectativas-selic](datasets/expectativas-selic.md) |
| `expectativas-inflacao-12-meses` | Focus: inflação esperada nos próximos 12 meses | API Olinda | 2001-11 em diante | [expectativas-inflacao-12-meses](datasets/expectativas-inflacao-12-meses.md) |
| `expectativas-inflacao-24-meses` | Focus: inflação esperada do 13º ao 24º mês | API Olinda | 2021-03 em diante | [expectativas-inflacao-24-meses](datasets/expectativas-inflacao-24-meses.md) |
| `expectativas-top5-mensais` | Focus Top 5: expectativas mensais | API Olinda | 2001-11 em diante | [expectativas-top5-mensais](datasets/expectativas-top5-mensais.md) |
| `expectativas-top5-anuais` | Focus Top 5: expectativas anuais | API Olinda | 2001-11 em diante | [expectativas-top5-anuais](datasets/expectativas-top5-anuais.md) |
| `expectativas-top5-trimestrais` | Focus Top 5: expectativas trimestrais | API Olinda | 2021-09 em diante | [expectativas-top5-trimestrais](datasets/expectativas-top5-trimestrais.md) |
| `expectativas-top5-selic` | Focus Top 5: Selic esperada por reunião | API Olinda | 2004-11 em diante | [expectativas-top5-selic](datasets/expectativas-top5-selic.md) |
| `expectativas-top5-inflacao-12-meses` | Focus Top 5: inflação esperada nos próximos 12 meses | API Olinda | 2001-11 em diante | [expectativas-top5-inflacao-12-meses](datasets/expectativas-top5-inflacao-12-meses.md) |
| `expectativas-top5-inflacao-24-meses` | Focus Top 5: inflação esperada do 13º ao 24º mês | API Olinda | 2021-03 em diante | [expectativas-top5-inflacao-24-meses](datasets/expectativas-top5-inflacao-24-meses.md) |
| `expectativas-datas-referencia` | Focus: datas de referência dos rankings Top 5 (dimensão) | API Olinda | — | [expectativas-datas-referencia](datasets/expectativas-datas-referencia.md) |
| `juros-mensal` | Taxas de juros: ranking mensal por instituição (financiamento imobiliário) | API Olinda | 2012-01 em diante | [juros-mensal](datasets/juros-mensal.md) |
| `juros-diaria` | Taxas de juros: ranking diário por instituição, em janelas de 5 dias úteis | API Olinda | 2012-01 em diante | [juros-diaria](datasets/juros-diaria.md) |
| `juros-parametros-consulta` | Taxas de juros: segmentos e modalidades (dimensão) | API Olinda | — | [juros-parametros-consulta](datasets/juros-parametros-consulta.md) |
| `juros-consulta-datas` | Taxas de juros: janelas de datas disponíveis (dimensão) | API Olinda | 2012-01 em diante | [juros-consulta-datas](datasets/juros-consulta-datas.md) |
| `agencias` | Agências e dependências das instituições financeiras, com CNPJ, endereço e município IBGE (um retrato por data da posição, acumulado) | API Olinda | 2026-12 em diante, com lacunas nos dias sem coleta | [agencias](datasets/agencias.md) |
| `pagamentos-meios-mensal` | Meios de pagamento: valor e quantidade por instrumento, por mês | API Olinda | 2002-04 em diante | [pagamentos-meios-mensal](datasets/pagamentos-meios-mensal.md) |
| `pagamentos-meios-trimestral` | Meios de pagamento: valor e quantidade por instrumento, por trimestre | API Olinda | 2015-T1 em diante | [pagamentos-meios-trimestral](datasets/pagamentos-meios-trimestral.md) |
| `pagamentos-cartoes-transacoes` | Meios de pagamento: cartões emitidos e ativos e transações, por bandeira, função e produto | API Olinda | 2011-T1 em diante | [pagamentos-cartoes-transacoes](datasets/pagamentos-cartoes-transacoes.md) |
| `pagamentos-cartoes-portador` | Meios de pagamento: anuidade e programas de recompensa dos cartões | API Olinda | 1999-T1 em diante | [pagamentos-cartoes-portador](datasets/pagamentos-cartoes-portador.md) |
| `pagamentos-cartoes-intercambio` | Meios de pagamento: tarifa de intercâmbio dos cartões | API Olinda | 1999-T1 em diante | [pagamentos-cartoes-intercambio](datasets/pagamentos-cartoes-intercambio.md) |
| `pagamentos-cartoes-desconto` | Meios de pagamento: taxa de desconto dos cartões | API Olinda | 1999-T1 em diante | [pagamentos-cartoes-desconto](datasets/pagamentos-cartoes-desconto.md) |
| `pagamentos-estabelecimentos-credenciados` | Meios de pagamento: estabelecimentos credenciados por bandeira | API Olinda | 1999-T1 em diante | [pagamentos-estabelecimentos-credenciados](datasets/pagamentos-estabelecimentos-credenciados.md) |
| `pagamentos-estabelecimentos-uf` | Meios de pagamento: estabelecimentos por UF e forma de captura | API Olinda | 2006-T1 em diante | [pagamentos-estabelecimentos-uf](datasets/pagamentos-estabelecimentos-uf.md) |
| `pagamentos-terminais-pos-uf` | Meios de pagamento: terminais POS e PDV por UF | API Olinda | 2006-T1 em diante | [pagamentos-terminais-pos-uf](datasets/pagamentos-terminais-pos-uf.md) |
| `pagamentos-terminais-atm` | Meios de pagamento: terminais ATM por UF, função e localização | API Olinda | 2006-T1 em diante | [pagamentos-terminais-atm](datasets/pagamentos-terminais-atm.md) |
| `pagamentos-operacoes-intrabancarias` | Meios de pagamento: operações intrabancárias | API Olinda | 2005-T1 em diante | [pagamentos-operacoes-intrabancarias](datasets/pagamentos-operacoes-intrabancarias.md) |
| `pagamentos-transacoes-canal` | Meios de pagamento: transações por canal de acesso | API Olinda | 2005-T1 em diante | [pagamentos-transacoes-canal](datasets/pagamentos-transacoes-canal.md) |
| `sicor-custeio-municipio-produto` | Crédito rural (SICOR): custeio por município e produto | API Olinda | 2013-01 em diante | [sicor-custeio-municipio-produto](datasets/sicor-custeio-municipio-produto.md) |
| `sicor-investimento-municipio-produto` | Crédito rural (SICOR): investimento por município e produto (só código de município do BCB) | API Olinda | 2013-01 em diante | [sicor-investimento-municipio-produto](datasets/sicor-investimento-municipio-produto.md) |
| `sicor-municipio-finalidade` | Crédito rural (SICOR): custeio, investimento, comercialização e industrialização por município | API Olinda | 2013-01 em diante | [sicor-municipio-finalidade](datasets/sicor-municipio-finalidade.md) |

## Como o BCB publica

- **Cosif e ESTBAN** saem como arquivos ZIP com CSV, listados por uma API interna do site do BCB. Desde o Comunicado 44.132/2025, as datas-base de cada trimestre são publicadas de uma vez: janeiro a março em 31 de maio, abril a junho em 31 de agosto, julho a setembro em 30 de novembro e outubro a dezembro em 31 de março do ano seguinte. Cada publicação da ESTBAN reabrange os últimos seis meses.
- **SCR.data** sai como um ZIP por ano (`scrdata_<ano>.zip`) com um CSV por mês, atualizado no último dia útil de cada mês, com os dados do mês encerrado há cerca de 30 dias.
- **SCR por sub-região e Pix** saem pela API OData Olinda, um mês por consulta. O Pix publica também o mês corrente, ainda incompleto.
- **Agências, meios de pagamento e crédito rural (SICOR)** saem pelo Olinda, cada um de um jeito. As **agências** (`Informes_Agencias`) só têm a posição vigente (retrato diário, uma consulta, sem histórico): o fetcher acumula um arquivo do bruto e uma partição do lake por data da posição, e o dia em que a coleta não roda fica sem retrato. Os **meios de pagamento** (`MPV_DadosAbertos`, 12 funções) aceitam só um parâmetro de piso do período: `$filter`, `$orderby` e `$skip` dão erro 500, então o fetcher pede cada ano pelo piso e descarta o que vem depois; os valores das séries `pagamentos-meios-*` estão em R$ milhões e as quantidades em milhares (unidades deduzidas). O **SICOR** (`SICOR` v2) é consultado um mês de emissão por vez (`$top` até 100 mil; acima disso e com `$skip` a fonte dá 500). Os três conjuntos municipais do SICOR trazem o código de município do BCB; só dois trazem também o do IBGE.
- **Focus (expectativas de mercado) e taxas de juros** saem pelos conjuntos de entidades do Olinda (`Expectativas` v1 e `taxaJuros` v2), que a API serve por consulta, sem `ETag`, sem `Last-Modified` e sem `HEAD`. O fetcher pagina por intervalo da data (nunca por `$skip`, que fica lento em deslocamentos altos), guarda um arquivo por conjunto e ano e, a cada execução, rebaixa só os 14 dias que antecedem a última data guardada, para pegar revisões. As estatísticas do Focus são de todo dia útil (o relatório sai às segundas-feiras); as taxas de juros saem em janelas de 5 dias úteis.

Cada dataset tem uma pasta própria no bruto, com o nome do dataset, e o arquivo leva o mesmo prefixo: `<dataset>/<dataset>_<período>[@AAAAMMDD].<ext>` (`estban-agencia/estban-agencia_2024-06@20261101.zip`, `scr/scr_2024@20261101.zip`, `pix-municipio-transacoes/pix-municipio-transacoes_2025-09.json`). A exceção é o `cosif`: os oito segmentos dividem a pasta `cosif/` e os arquivos são `cosif_<segmento>_AAAA-MM@AAAAMMDD.<ext>`. O fetcher guarda cada versão baixada com a data de coleta no nome (`@AAAAMMDD`); o Pix e o SCR por sub-região, que o Olinda serve sem data de modificação, ficam sem carimbo e são regravados quando o conteúdo muda. O lake converte a versão mais recente de cada arquivo. Os conjuntos do Olinda (Focus e taxas de juros) têm uma pasta cada, com um arquivo por ano (`<conjunto>_<ano>@AAAAMMDD.json`; as dimensões, `<conjunto>@AAAAMMDD.json`; o retrato das agências, `agencias_<AAAA-MM-DD da posição>@AAAAMMDD.json`). O Olinda não informa a data de modificação, então o carimbo é o dia da coleta que mudou o conteúdo: o fetcher grava uma versão nova do ano só quando as linhas mudaram e mantém as anteriores.

## Como os conjuntos se relacionam

- **Cosif × ESTBAN.** A ESTBAN é um subsistema do Cosif: cada verbete agrega contas do balancete 4010, aberto por município (ou agência). Os totais por instituição deveriam se aproximar, mas não coincidem; veja os cuidados de uso da [ESTBAN por município](datasets/estban-municipio.md).
- **SCR.data × SCR por sub-região.** As duas bases vêm do documento 3040 (SCR). O SCR.data detalha mais recortes e está em reais; o SCR por sub-região está em **milhares de reais** e abre por CEP e classe de risco. Os totais por tipo de cliente ficam entre 0,89 e 1,01 um do outro.
- **Focus × Focus Top 5.** Os conjuntos `expectativas-top5-*` repetem os indicadores dos conjuntos completos, mas só com o grupo Top 5, por horizonte (`tipo_calculo`); não se somam nem se comparam sem filtrar a mesma data e o mesmo período. A dimensão `expectativas-datas-referencia` traz as datas de referência desses rankings.
- **`juros-mensal` × `juros-diaria`.** As seis modalidades de financiamento imobiliário aparecem nos dois, com os mesmos números (a consulta unificada do BCB inclui as modalidades mensais): use um ou outro, não os dois juntos.
- **SCR × Cosif.** O SCR conta operações acima do limite de identificação (R$ 1.000 até maio de 2016, R$ 200 depois); o Cosif traz o saldo contábil inteiro. O BCB avisa que os totais podem divergir.

## Quebras que valem para mais de um conjunto

| Desde | Mudança | Afeta |
|---|---|---|
| até 1988-12 | Valores em cruzado (Cz$) | `cosif`, `estban-*` |
| 1989-01 | Cruzado novo (NCz$) | `cosif`, `estban-*` |
| 1990-03 | Cruzeiro (Cr$) | `cosif`, `estban-*` |
| 1993-08 | Cruzeiro real (CR$) | `cosif`, `estban-*` |
| 1994-07 | Real (R$) | `cosif`, `estban-*` |
| 2016-06 | Limite de identificação do SCR cai de R$ 1.000 para R$ 200 | `scr`, `scr-sub-regiao` |
| 2025-01 | Novo plano de contas Cosif (contas de 10 dígitos) | `cosif` |
| 2025-01 | Ativo problemático passa a considerar só operações marcadas pelas instituições (característica especial 19) | `scr` |

Os valores do Cosif e da ESTBAN estão sempre na moeda da data-base, sem conversão nem correção monetária; a coluna `moeda` de cada linha diz qual é.
