# Changelog

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [0.11.1] - 2027-01-01

### Alterado

- `bcb_microdados_fetcher.lake` foi dividido por assunto nos módulos `lake_*`; os nomes continuam importáveis de `bcb_microdados_fetcher.lake`, o logger é o mesmo e o que chega ao lake não muda.

## [0.11.0] - 2027-01-01

### Corrigido

- **Mês do Olinda ainda não publicado (`{"value": []}`) não reprova mais a auditoria do lake.** O `convert` já pulava o arquivo, mas o `inventory` o listava como se devesse virar Parquet; agora vem como `vazio`. Vale para `pix-municipio-transacoes` e `scr-sub-regiao`.

### Alterado

- **`sync --dry-run` e `pipeline --dry-run` passam a sair com erro quando a listagem da fonte falha, no todo ou em parte.** O resumo (e o `--summary-json`) conta e lista as falhas, com `status` `failed`. Antes, a falha parcial terminava com código 0. Com `BCB_DISCOVER=0`, a simulação de um grupo que só existe pela descoberta (ESTBAN e COSIF) também sai com erro, como o `sync` já saía. O `sync`, o `check` e o `list` mantêm os códigos de saída, os itens baixados e os pedidos à fonte.
- As linhas de log de falha de descoberta passam a ser escritas pela `quantilica-cli` e começam por `bcb-microdados:` (antes, `BCB:`). O `list` deixa de escrevê-las e passa a avisar (`BCB:`, nível de aviso) da listagem que falhou, do conjunto que sumiu do serviço e do grupo sem catálogo porque a descoberta está desligada.
- A coleta de falhas de descoberta passa a usar o gancho do host; o plugin exige `quantilica-cli>=0.39.0` (com uma versão anterior à 0.38.1, que não tem o gancho, o host avisa da falha ao carregar o plugin e o comando deste coletor não aparece).

## [0.10.2] - 2027-01-01

### Alterado

- A leitura dos CSVs de dentro do ZIP e a sua transcodificação para UTF-8 passa a vir do `quantilica-analytics`; o que chega ao lake não muda. O extra `analysis` passa a exigir `quantilica-analytics>=0.32.0`.

## [0.10.1] - 2027-01-01

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; `contrato()` e a mensagem de erro em uma linha usam `load_packaged_contract` e `one_line` do `quantilica-analytics`; a `DatasetEntry` e o `GroupInfo` (com o construtor `annual_datasets`) partem de `quantilica.core.catalog`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos; a CLI autônoma deixa de alterar `sys.argv`. Os pisos sobem para `quantilica-core>=0.45.0` e `quantilica-analytics>=0.25.0`.

### Removido

- Auxiliares de catálogo sem chamador no módulo interno `_catalog_base` (`static_dataset` e `monthly_datasets`). O catálogo não muda.

## [0.10.0] - 2026-12-25

### Adicionado

- **Três grupos novos do Olinda, 16 datasets, todos aditivos** (estes 16 não alteram nenhum dataset existente; a reconversão do lake que esta versão pede vem dos contratos tipados, descritos em Alterado). Cada um tem contrato de colunas tipado (`contract_version` 1), página em `docs/datasets/` e, no `sync`, o mesmo tratamento dos conjuntos do Focus e dos juros: sem `HEAD`, sem `ETag`, versão nova do bruto só quando o conteúdo muda, `verificado-hoje` no mesmo dia, ano fechado congelado, resposta vazia ou muito menor recusada.
  - **`agencias`** (serviço `Informes_Agencias` v1, cerca de 13,4 mil linhas por retrato): retrato diário das agências, com CNPJ em três colunas, endereço, `codigo_municipio_ibge` e `data_posicao`. A fonte só publica a posição vigente (`$filter` por outra data volta vazio) e não guarda histórico, então o fetcher **acumula um retrato por data da posição** (decisão do responsável de 25/12/2026; padrão novo, "retrato acumulado", `MODO_RETRATO`). Bruto: um arquivo por posição, `agencias/agencias_AAAA-MM-DD@AAAAMMDD.json`, com a data lida do campo `Posicao` da resposta (não do relógio) e o carimbo do dia da coleta; a mesma posição com o mesmo conteúdo não grava nada, a mesma posição com conteúdo diferente vira versão nova daquele dia, posição nova vira arquivo novo. Lake: um Parquet por arquivo de posição em `ano=`/`mes=` da posição (o `LakeWriter` particiona pelo arquivo, não pelo valor da linha), `data_posicao` (`date`) em toda linha; converter um dia novo não reconverte os antigos. Cerca de 650 KB de Parquet por dia (uns 235 MB por ano, 365 retratos) e 6 a 7 MB de JSON por dia no bruto (uns 2,3 GB por ano). **Dia sem coleta é lacuna sem recuperação** (a fonte não tem histórico), e o `check` e o `sync` não a tratam como erro; a página do dataset explica como reconhecer a lacuna e traz a receita em polars de agências abertas e fechadas entre duas datas. **Migração do ensaio**: o retrato de 23/12/2026 gravado como `agencias@20261225.json` não é lido (`convert` conta um erro); renomeie arquivo e sidecar para `agencias_2026-12-23@20261225.json` (receita na página do dataset; sem regra de renomeação, é dado de ensaio).
  - **`pagamentos-*`** (12 datasets do serviço `MPV_DadosAbertos` v1, uma função cada, apelido de grupo `pagamentos`): `pagamentos-meios-mensal`, `-meios-trimestral`, `-cartoes-transacoes`, `-cartoes-portador`, `-cartoes-intercambio`, `-cartoes-desconto`, `-estabelecimentos-credenciados`, `-estabelecimentos-uf`, `-terminais-pos-uf`, `-terminais-atm`, `-operacoes-intrabancarias` e `-transacoes-canal`. As funções só aceitam um parâmetro de **piso do período** (`@trimestre='20251'` devolve dali em diante; `$filter`, `$orderby` e `$skip` dão 500, e o conjunto `_Função` também): o fetcher pede cada ano pelo piso e descarta os anos seguintes (`MODO_FUNCAO`). A ordem da resposta varia por função (crescente, decrescente ou misturada); uma resposta que chega ao limite de 100.000 linhas sem passar do ano pedido é erro (truncada). Partição `ano`; ano fechado congela 200 dias depois de 31 de dezembro (90 no mensal), pela defasagem de publicação.
  - **`sicor-*`** (3 datasets do serviço `SICOR` v2, apelidos `sicor` e `credito-rural`): `sicor-custeio-municipio-produto` (`CusteioMunicipioProduto`), `sicor-investimento-municipio-produto` (`InvestMunicipioProduto`) e `sicor-municipio-finalidade` (`CusteioInvestimentoComercialIndustrialSemFiltros`). Um pedido por mês de emissão (`$filter` por `AnoEmissao` e `MesEmissao`, `$top` até 100.000; `MODO_ANO_MES`), um arquivo por ano, partição `ano`; o ano corrente refaz os três meses antes do último mês guardado (registros tardios); mês com 100 mil linhas ou mais é erro. O 500 que o plano de janeiro registrou em `CusteioMunicipioProduto` vinha de `$top` acima de 100 mil (e do `$skip`, que dá 500 em todo o serviço); com o filtro por ano e mês o conjunto responde. Os outros 14 conjuntos do SICOR (por UF, região, instituição e faixa, sem município) não são coletados.
  - Dois dos três do SICOR trazem `codigo_municipio_ibge` (7 dígitos, junta com `ibge-referencia/municipios`); `sicor-investimento-municipio-produto` só traz `codigo_municipio_bcb` (4 ou 5 dígitos, sem zeros à esquerda). A correspondência BCB para IBGE sai dos outros dois conjuntos e é um para um (5.504 códigos conferidos em 2025 e 2026, nenhuma ambiguidade, e todos os códigos do conjunto de investimento têm par). O código de UF do SICOR é o índice alfabético das siglas, não o do IBGE.
- `OlindaDataset`: campos `modo`, `param`, `param_start`, `month_key`, `freeze_days` (prazo de congelamento do ano, quando maior que a janela de rebaixa) e `posicao` (campo da fonte com a data do retrato); constantes `MODO_CHAVE`, `MODO_FUNCAO`, `MODO_ANO_MES`, `MODO_RETRATO` e `OLINDA_CONSULTA_MAXIMA`. `odata_sync` ganha `retrato_filename`, `data_do_retrato`, `latest_retrato` e `vigente_da_entrada`.
- Testes sem rede: servidor falso com funções de piso (500 em `$filter`, `$orderby` e `$skip`) e limite de `$top`, fixtures recortadas das respostas reais de 2026-12-25, e os grupos novos em `test_catalog_ano_corrente.py` (virada de ano). Retrato de `agencias`: mesma posição em dois dias, posição nova, republicação, lacuna, virada de mês e de ano no `sync` (`test_odata_modos.py`), no plugin (`test_plugin_grupos_novos.py`), no catálogo e no lake (`test_lake_retrato.py`).
- **Contrato de colunas** (`src/bcb_microdados_fetcher/contratos/<dataset>.columns.toml`, 23 arquivos empacotados com o fetcher e lidos por `bcb_microdados_fetcher.lake.contrato()`): nomes descritivos, nome na fonte (por era), tipo, formato, sentinelas, descrição e unidade de cada coluna dos 23 datasets. A tabela Variáveis de cada página em `docs/datasets/` passa a derivar deles.
- Conferência dos contratos sobre o bruto inteiro (as versões vigentes de cada arquivo, 4.382 arquivos e membros de ZIP, 853,5 milhões de linhas dos 23 datasets): nenhuma falha de cast e nenhuma coluna fora do contrato. Dois achados entraram nos contratos: `scr-sub-regiao.quantidade_operacoes` é `int64` (cinco linhas de 2012 trazem o estouro de um inteiro de 32 bits da fonte, valores negativos que o lake espelha) e `cosif.codigo_agencia` vem vazio em todas as linhas.
- `scr-sub-regiao`: `contract_version` sobe para 3 (a coluna `quantidade_operacoes` passou de `int32` a `int64`; um Parquet gravado com a versão 2 é reconvertido sem `--force`).
- `lake`: `contrato()` e mensagens de erro de conversão com todas as linhas do erro do motor (coluna, contagem e exemplos), em vez de só a primeira.

### Alterado

- **BREAKING (para quem lê o lake): o Parquet passa a ser tipado pelo contrato** (`contract_version` 2, `quantilica.schema_version` 2). Os nomes de coluna e os tipos mudam; um lake gerado por versões anteriores precisa ser reconstruído (`convert --force` não basta: misturaria colunas antigas e novas). Os nomes que mudam (os demais mantêm o nome):
  - `scr`: `uf` → `sigla_uf`, `segmento` → `segmento_instituicao`, `cliente` → `tipo_cliente`, `origem` → `origem_recursos`, `numero_de_operacoes` → `quantidade_operacoes`, `sigilo` → `em_sigilo`, `a_vencer_ate_90_dias` → `valor_a_vencer_ate_90_dias`, `a_vencer_de_91_ate_360_dias` → `valor_a_vencer_de_91_ate_360_dias`, `a_vencer_de_361_ate_1080_dias` → `valor_a_vencer_de_361_ate_1080_dias`, `a_vencer_de_1081_ate_1800_dias` → `valor_a_vencer_de_1081_ate_1800_dias`, `a_vencer_de_1801_ate_5400_dias` → `valor_a_vencer_de_1801_ate_5400_dias`, `a_vencer_acima_de_5400_dias` → `valor_a_vencer_acima_de_5400_dias`, `carteira_a_vencer` → `valor_carteira_a_vencer`, `vencido_de_15_ate_90_dias` → `valor_vencido_de_15_ate_90_dias`, `vencido_acima_de_90_dias` → `valor_vencido_acima_de_90_dias`, `carteira_vencida` → `valor_carteira_vencida`, `carteira_ativa` → `valor_carteira_ativa`, `carteira_inadimplencia` → `valor_carteira_inadimplencia`, `ativo_problematico` → `valor_ativo_problematico`.
  - `estban-agencia`: `data_base` → `competencia`, `uf` → `sigla_uf`, `codmun` → `codigo_municipio_bcb`, `municipio` → `nome_municipio`, `cnpj` → `cnpj_basico`, `codmun_ibge` → `codigo_municipio_ibge`, `verbete_codigo` → `codigo_verbete`, `verbete_nome` → `nome_verbete`, `moeda` → `simbolo_moeda`, `agencia` → `cnpj_agencia`.
  - `estban-municipio`: `data_base` → `competencia`, `uf` → `sigla_uf`, `codmun` → `codigo_municipio_bcb`, `municipio` → `nome_municipio`, `cnpj` → `cnpj_basico`, `codmun_ibge` → `codigo_municipio_ibge`, `verbete_codigo` → `codigo_verbete`, `verbete_nome` → `nome_verbete`, `moeda` → `simbolo_moeda`, `agen_esperadas` → `quantidade_agencias_esperadas`, `agen_processadas` → `quantidade_agencias_processadas`.
  - `cosif`: `data_base` → `competencia`, `documento` → `codigo_documento`, `cnpj` → `cnpj_basico`, `agencia` → `codigo_agencia`, `cod_congl` → `codigo_conglomerado`, `nome_congl` → `nome_conglomerado`, `conta` → `codigo_conta`, `saldo` → `valor_saldo`, `realizavel_ate_3m` → `valor_realizavel_ate_3_meses`, `realizavel_apos_3m` → `valor_realizavel_apos_3_meses`, `moeda` → `simbolo_moeda`, `plano` → `plano_contas`.
  - `pix-municipio-transacoes`: `codigo_ibge` → `codigo_municipio_ibge`, `municipio` → `nome_municipio`, `uf_ibge` → `codigo_uf`, `estado` → `nome_uf`, `regiao` → `nome_regiao`, `vl_pagador_pf` → `valor_pagador_pf`, `vl_pagador_pj` → `valor_pagador_pj`, `vl_recebedor_pf` → `valor_recebedor_pf`, `vl_recebedor_pj` → `valor_recebedor_pj`, `qt_pagador_pf` → `quantidade_pagador_pf`, `qt_pagador_pj` → `quantidade_pagador_pj`, `qt_recebedor_pf` → `quantidade_recebedor_pf`, `qt_recebedor_pj` → `quantidade_recebedor_pj`, `qt_pes_pagador_pf` → `quantidade_pessoas_pagador_pf`, `qt_pes_pagador_pj` → `quantidade_pessoas_pagador_pj`, `qt_pes_recebedor_pf` → `quantidade_pessoas_recebedor_pf`, `qt_pes_recebedor_pj` → `quantidade_pessoas_recebedor_pj`.
  - `scr-sub-regiao`: `cliente` → `tipo_cliente`, `estado` → `sigla_uf`, `sub_regiao` → `codigo_sub_regiao`, `operacoes` → `quantidade_operacoes`, `carteira` → `valor_carteira`, `a_vencer_ate_90_dias` → `valor_a_vencer_ate_90_dias`, `a_vencer_de_91_a_360_dias` → `valor_a_vencer_de_91_a_360_dias`, `a_vencer_de_361_a_1080_dias` → `valor_a_vencer_de_361_a_1080_dias`, `a_vencer_de_1081_a_1800_dias` → `valor_a_vencer_de_1081_a_1800_dias`, `a_vencer_de_1801_a_5400_dias` → `valor_a_vencer_de_1801_a_5400_dias`, `a_vencer_acima_de_5400_dias` → `valor_a_vencer_acima_de_5400_dias`, `vencido_acima_de_15_dias` → `valor_vencido_acima_de_15_dias`.
  - `expectativas-*` (os 13 conjuntos do Focus): `data` → `data_expectativa`, `numero_respondentes` → `quantidade_respondentes`, `base_calculo` → `codigo_base_calculo`; `data_referencia` → `ano_projetado` (`expectativas-anuais` e `expectativas-top5-anuais`), `competencia_projetada` (`expectativas-mensais` e `expectativas-top5-mensais`) ou `trimestre_projetado` (`expectativas-trimestrais` e `expectativas-top5-trimestrais`); em `expectativas-datas-referencia`, `data_referencia1` → `data_referencia_1` e `data_referencia2` → `data_referencia_2`. `indicador`, `indicador_detalhe`, `reuniao`, `suavizada`, `tipo_calculo`, `media`, `mediana`, `desvio_padrao`, `coeficiente_variacao`, `minimo` e `maximo` mantêm o nome.
  - `juros-diaria`: `inicio_periodo` → `data_inicio_periodo`, `fim_periodo` → `data_fim_periodo`, `segmento` → `nome_segmento`, `modalidade` → `nome_modalidade`, `instituicao_financeira` → `nome_instituicao_financeira`, `taxa_juros_ao_mes` → `percentual_juros_ao_mes`, `taxa_juros_ao_ano` → `percentual_juros_ao_ano`, `cnpj8` → `cnpj_basico`.
  - `juros-mensal`: `modalidade` → `nome_modalidade`, `instituicao_financeira` → `nome_instituicao_financeira`, `taxa_juros_ao_mes` → `percentual_juros_ao_mes`, `taxa_juros_ao_ano` → `percentual_juros_ao_ano`, `cnpj8` → `cnpj_basico`, `mes` → `data_mes`, `ano_mes` → `competencia`.
  - `juros-parametros-consulta`: `segmento` → `nome_segmento`, `modalidade` → `nome_modalidade`.
  - `juros-consulta-datas`: `inicio_periodo` → `data_inicio_periodo`, `fim_periodo` → `data_fim_periodo`.
- **BREAKING: tipos.**
  - Valores em reais passam de `double` a `decimal(p,s)` exato: `decimal(18,2)` no SCR; `decimal(20,2)` no COSIF, no Pix e no SCR por sub-região. O `valor` do ESTBAN passa de `int64` a `decimal(20,0)` (a fonte não tem centavos).
  - Datas: `data_base` do SCR passa de texto a `date` (o último dia do mês, como a fonte); `competencia` do ESTBAN e do COSIF passa de inteiro `AAAAMM` a `date` (o primeiro dia do mês); `data_mes` e `competencia` de `juros-mensal`, de texto a `date`; `competencia_projetada` do Focus mensal, de texto `MM/AAAA` a `date`; `ano_projetado` do Focus anual, de texto a `int32`.
  - Contagens: `int32` no SCR (`quantidade_operacoes`, que era `double`), no ESTBAN (`quantidade_agencias_*`), no Focus (`quantidade_respondentes`), nas taxas de juros (`posicao`) e nas pessoas do Pix (`quantidade_pessoas_*`); as transações do Pix continuam `int64`.
  - Códigos viram texto: `codigo_documento` do COSIF, `codigo_municipio_bcb` e `codigo_municipio_ibge` do ESTBAN e `codigo_base_calculo` do Focus (todos eram inteiros). `suavizada` passa de texto `S`/`N` a lógica; `em_sigilo` (antes `sigilo`) continua lógica.
- **COSIF: um Parquet por segmento e mês, sempre.** Os leiautes de cabeçalho da fonte (com e sem `ATRIBUTO`, `AGENCIA`, `REALIZAVEL ATE 3M`) cabem no mesmo contrato; a coluna que um leiaute não traz fica nula. Some o `cosif_<segmento>_<AAAAMM>-v2.parquet` que o conversor anterior gravava quando dois leiautes caíam no mesmo mês (o lake atual não tem nenhum), e `COSIF_CONVERTER_VERSION` sobe a `"2"`.
- **SCR:** o `-1` do número de operações é agora a sentinela da coluna no contrato (continua nulo no lake) e `sigilo` passa a se chamar `em_sigilo`.
- **ESTBAN:** o CNPJ de 14 dígitos da agência (`agencia`) passa a se chamar `cnpj_agencia`, e o CNPJ de 8 dígitos da instituição (`cnpj`), `cnpj_basico`.
- **Mais rigor.** Um valor monetário do Pix ou do SCR por sub-região com mais de 2 casas decimais (que o conversor anterior arredondava em silêncio), ou um valor que não é número em qualquer coluna, passa a falhar a conversão do arquivo, com a coluna e exemplos na mensagem. O mesmo vale para uma coluna nova no CSV do SCR, do ESTBAN ou do COSIF e no JSON do Olinda, que antes virava coluna de texto.
- Datasets do Olinda: o conversor não renomeia nem converte mais as colunas por conta própria (`_snake`, `_ODATA_*`): o contrato diz como cada uma é lida.
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`); os pisos de versão são fixados na release.

### Removido

- `LAYOUT_REVISION`, `COSIF_CONTRACT_VERSION` e o contrato "vazio" que só gravava a revisão de layout no rodapé: a versão do contrato real (`contract_version` 2) faz esse papel e reconverte o lake sozinha.

### Corrigido

- `cosif`: a conversão de um mês com leiautes de cabeçalho diferentes (por exemplo `cooperativas` com e sem `ATRIBUTO`) volta a funcionar com o `quantilica-analytics` 0.24.0. A coluna do contrato que o membro não traz deixou de ser gravada como nula no membro (consta em `quantilica.missing_columns`), e o arquivo do mês, que tem um esquema só, passou a recusar o grupo ("declare it in `schema`"). O conversor declara o esquema do contrato ao gravar o grupo: a coluna ausente fica nula nas linhas do membro, como antes. Nos demais datasets, a coluna do contrato que o arquivo não traz deixa de ser gravada como coluna nula e passa a constar só em `quantilica.missing_columns`.
- `lake`: o tratador de bytes que o cp1252 deixa indefinidos (0x81, 0x8D, 0x8F, 0x90, 0x9D) nunca valia, porque o CPython reporta esse erro como `charmap`; um CSV da COSIF com um desses bytes virava erro de conversão em vez de passar o byte como o caractere C1 de mesmo código.

## [0.9.3] - 2026-12-13

### Corrigido

- `convert` sem o extra `analysis` sai com código 1 e a instrução de instalação, sem traceback: a falta do extra volta a ser `ImportError`, que o `convert` do SDK trata.
- **Piso real do `polars`.** O extra `analysis` passa de `polars>=1.0.0` para `polars>=1.31.0`: nas versões anteriores a suíte falha. O `typer` do grupo de desenvolvimento sobe de `>=0.15.0` para `>=0.15.4`, primeira versão que renderiza o `--help` com o `click` atual.

## [0.9.2] - 2026-12-11

### Corrigido

- `lake`: os meses do COSIF sem nenhuma linha de dados não geram Parquet por não terem o que converter: os publicados só com cabeçalho (consórcios de 1988-07 a 1991-08, 38 arquivos, e cooperativas de 1988-07 a 1988-11, 5 arquivos) e os de 2009 a 2017 cujo CSV traz só a linha "NAO EXISTE DADOS PARA ESTE SEGMENTO" (no acervo atual são 218 arquivos ao todo, de consórcios, liquidação, conglomerados e cooperativas). Antes ficavam sem Parquet e sem motivo, e a auditoria do lake os acusava; agora o `inventory()` declara cada um como ignorado com o motivo `vazio`, sem alterar o que já era convertido. Exige `quantilica-core` com o motivo `vazio` (release do núcleo antes deste).
- **Token de trimestre sem zero à esquerda.** O ramo de partição trimestral do `storage.py` gravava `AAAA-T03`; a convenção do projeto é `AAAA-T3`. Nenhum dataset desta fonte tem partição trimestral e nenhum arquivo do acervo tem o token com zero, então não há o que renomear: é só a correção do código para o dia em que um conjunto trimestral entrar.

### Alterado

- Piso de `quantilica-core` sobe de 0.25.0 para 0.32.0 (motivo de exclusão `vazio` em `SKIP_REASONS`), na dependência base e no extra `docs`.


## [0.9.1] - 2026-12-10

### Corrigido

- **`inventory()` do COSIF voltava a falhar com o `quantilica-core` publicado.** A 0.9.0 declarava o motivo `vazio` para os meses do COSIF sem linha de dados, valor que só uma versão do `quantilica-core` ainda não publicada aceita; com o core 0.31.0 o `inventory()` levantava `Invalid skip_reason 'vazio'`. A 0.9.1 retira essa mudança (volta o comportamento da 0.8.0 para esses meses) e a correção volta numa versão que exija o core que traz o motivo.

## [0.9.0] - 2026-12-10

### Alterado

- **Ids em kebab para a ESTBAN, o SCR e o Pix.** O grupo do catálogo, a pasta do bruto e o dataset do lake passam a ter o mesmo nome, na gramática dos identificadores (minúsculas, dígitos e hífen): `estban_agencia` vira `estban-agencia`, `estban_municipio` vira `estban-municipio`, `pix_municipio_transacoes` vira `pix-municipio-transacoes` e `scr_sub_regiao` vira `scr-sub-regiao`. O `scr` mantém o id e a pasta. O `alias` do `_dataset.json` não muda (o id com `-` trocado por `_`).
- **ESTBAN: uma pasta por dataset.** A pasta única `estban/` guardava os arquivos por município e por agência. Cada série passa a ter a própria pasta (`estban-municipio/` e `estban-agencia/`), e o conversor do lake identifica o dataset pela pasta, não mais pelo nome do arquivo nem pelas colunas. As páginas dos dois datasets declaram `colecao: estban`.
- **Nome dos arquivos do bruto.** O prefixo é sempre o nome da pasta: `estban-agencia/estban-agencia_AAAA-MM@AAAAMMDD.zip`, `estban-municipio/estban-municipio_AAAA-MM@AAAAMMDD.zip`, `pix-municipio-transacoes/pix-municipio-transacoes_AAAA-MM.json`, `scr-sub-regiao/scr-sub-regiao_AAAA-MM.json` e, no SCR, `scr/scr_AAAA@AAAAMMDD.zip` (era `scrdata_AAAA@...`; o `base_id` do SCR passa de `scrdata` para `scr`). O Pix e o SCR por sub-região seguem sem carimbo. O nome do arquivo na origem (`scrdata_<ano>.zip`) não muda.
- **Id da entrada igual ao nome do arquivo sem o carimbo e a extensão.** As entradas mensais da ESTBAN, do COSIF, do Pix e do SCR por sub-região passam de `<base>_AAAA_MM` para `<base>_AAAA-MM` (por exemplo, `estban-agencia_1988-07`, `cosif_bancos_1988-07`).
- **Apelidos de grupo só com hífen.** Valem `estban` (reúne `estban-agencia` e `estban-municipio`), `estatistica-bancaria` (idem), `scr-data`, `pix-municipio` e `scr-risco`, além de `padrao`, `credito`, `pix`, `bancos`, `balancetes` e `balancos`. Deixam de valer os ids antigos e os apelidos com sublinhado (`scr_data`, `estatistica_bancaria`, `pix_municipio`, `scr_risco`).
- **Descoberta e `sync`.** A listagem da ESTBAN alimenta dois grupos: uma falha da listagem passa a contar como um erro de descoberta por grupo (`descoberta:estban-agencia` e `descoberta:estban-municipio`).
- **Documentação dos dados.** As páginas e os esquemas de referência dos quatro datasets foram renomeados; a verificação de `docs/` passa em modo estrito, sem avisos.
- **O lake só lê os nomes novos.** Bruto ainda nas pastas e prefixos antigos (`estban/`, `pix_municipio_transacoes/`, `scr_sub_regiao/`) não é reconhecido, e na pasta `scr/` só são convertidos os arquivos `scr_*`: um `scrdata_*` é ignorado (aparece como não tabular no `inventory()`), para não gravar chaves antigas ao lado das novas na mesma partição.
- **Atualização do acervo existente (obrigatória).** (1) Renomeie o bruto com a regra abaixo **antes do primeiro `sync`** com esta versão: sem isso o `sync` não encontra os arquivos nos caminhos novos e baixa tudo de novo. (2) Reconstrua do zero o lake dos datasets renomeados (`scr`, `estban-agencia`, `estban-municipio`, `pix-municipio-transacoes` e `scr-sub-regiao`): a chave do arquivo bruto faz parte do nome do Parquet, então os Parquet gravados com a chave antiga ficariam ao lado dos novos e duplicariam as linhas (no `scr`, que mantém a pasta e o id); `estban-*`, `pix-municipio-transacoes` e `scr-sub-regiao` também mudam de pasta e de nome de view.

### Adicionado

- **Regra de renomeação do bruto** (`bcb_microdados_fetcher.renomeacoes.renomear`, ponto de entrada `quantilica.renomeacoes`). Recebe o caminho relativo à raiz do bruto e devolve o caminho novo: `bcb-microdados/estban/estban_agencia_1988-07@20230810.zip` vira `bcb-microdados/estban-agencia/estban-agencia_1988-07@20230810.zip`, e o mesmo para `estban_municipio`, `pix_municipio_transacoes`, `scr_sub_regiao` e `scrdata_*`. Não inventa carimbo (arquivo sem `@carimbo` segue sem, o existente é mantido), é idempotente (nome novo devolve `None`), aceita o caminho do sidecar `.manifest.json`, que segue o arquivo, e levanta `ValueError` para nome fora do padrão sob uma pasta antiga, em vez de adivinhar.
- Testes da regra com nomes reais e, com `BCB_MICRODADOS_RAW_DIR` apontando para o bruto, uma verificação de todos os arquivos das pastas antigas (nenhum erro, regra idempotente, nenhum destino repetido, nome novo válido pela norma de identificadores).

### Corrigido

- `lake`: os meses do COSIF sem nenhuma linha de dados não geram Parquet por não terem o que converter: os publicados só com cabeçalho (consórcios de 1988-07 a 1991-08, 38 arquivos, e cooperativas de 1988-07 a 1988-11, 5 arquivos) e os de 2009 a 2017 cujo CSV traz só a linha "NAO EXISTE DADOS PARA ESTE SEGMENTO" (no acervo atual são 218 arquivos ao todo, de consórcios, liquidação, conglomerados e cooperativas). Antes ficavam sem Parquet e sem motivo, e a auditoria do lake os acusava; agora o `inventory()` declara cada um como ignorado com o motivo `vazio`, sem alterar o que já era convertido. Exige `quantilica-core` com o motivo `vazio` (release do núcleo antes deste).

## [0.8.0] - 2026-12-09

### Adicionado

- Teste da falta do extra `analysis` no `convert`.
- **17 grupos do Focus (`expectativas-*`) e das taxas de juros (`juros-*`).** Cada conjunto é um grupo, com o nome do dataset do lake e da pasta do bruto (`expectativas-selic`, `juros-mensal`), na gramática dos identificadores. `quantilica bcb-microdados sync expectativas juros` coleta, do Olinda, os 13 conjuntos de entidades do serviço `Expectativas` v1 (as estatísticas do Focus: mensais, anuais, trimestrais, Selic, inflação em 12 e em 24 meses, os mesmos do Top 5 e as datas de referência dos rankings) e os 4 do serviço `taxaJuros` v2 (ranking mensal, consulta unificada diária e as duas dimensões, de modalidades e de janelas). `expectativas` e `juros` são apelidos de grupo que reúnem os 13 e os 4 conjuntos; `expectativas-focus`, `focus`, `taxas-juros` e `taxa-juros` valem também. `GROUP_ALIASES` passa a aceitar lista de grupos (`resolve_group()` expande o apelido).
- **Sync incremental por intervalo de chave.** A API do Olinda não manda `ETag` nem `Last-Modified`, recusa `HEAD` e `/$count` e fica muito lenta em `$skip` alto. O fetcher pagina por `$filter` na coluna de data (`quantilica.core.odata`, páginas de 20 mil linhas), guarda um arquivo JSON por conjunto e ano (`expectativas-selic/expectativas-selic_2026@20261209.json`; as dimensões, `<conjunto>/<conjunto>@AAAAMMDD.json`) e, a cada execução, rebaixa só os 14 dias antes da última data guardada (o ano inteiro nos anos novos e nos conjuntos pequenos), trocando no arquivo as linhas da janela. Anos fechados há mais de 14 dias e verificados depois disso ficam congelados (nenhuma requisição); o ano corrente é verificado uma vez por dia; `--force` rebaixa o ano inteiro. O carimbo do nome é o dia da coleta que mudou o conteúdo (a Olinda não informa a data de modificação): o arquivo só ganha versão nova quando o conteúdo muda (serialização determinística, mesmo sha256), a versão anterior fica como está e o lake converte a mais recente, sem reconverter o que não mudou (`odata_sync.latest_version` acha a versão vigente). Resposta vazia ou muito menor do que o que já havia na janela é erro e não apaga nada; uma interrupção no meio da paginação não deixa arquivo pela metade.
- **Política do host do Olinda.** O cliente padrão do fetcher espaça as requisições em 1 s, limita a 2 as simultâneas e, num 429 (inclusive com corpo HTML), pausa o host inteiro (30 s, dobrando até 300 s, ou o `Retry-After` do servidor). Vale também para o Pix e o SCR por sub-região, que usam o mesmo host.
- **Lake: 17 datasets novos** em `bcb-microdados`: `expectativas-{mensais,anuais,trimestrais,selic,inflacao-12-meses,inflacao-24-meses,top5-mensais,top5-anuais,top5-trimestrais,top5-selic,top5-inflacao-12-meses,top5-inflacao-24-meses,datas-referencia}`, `juros-mensal`, `juros-diaria`, `juros-parametros-consulta` e `juros-consulta-datas`. Os conjuntos com data são particionados por `ano` (o ano da data, um Parquet por ano); as dimensões não têm partição. Nenhuma coluna da fonte é descartada: os nomes viram `snake_case` (`baseCalculo`, `base_calculo`), as datas viram data, as estatísticas e taxas, ponto flutuante, e códigos e CNPJ ficam texto.
- **`inventory()` no conversor do lake.** Lista, por arquivo bruto, o dataset que ele alimenta ou o motivo de não alimentar nenhum (`superado` para as versões anteriores, `nao_tabular`), para a auditoria de cobertura do lake.
- Descoberta: com a rede ligada, o catálogo confere o documento de cada serviço OData do Olinda; conjunto declarado que o serviço deixou de publicar é falha do grupo, e conjunto novo é só aviso (`DiscoveryReport.odata_novos`).
- Documentação dos dados das 17 páginas novas e da página da fonte; fixtures gravadas da API (12/2026) e um servidor falso que recusa o que o Olinda recusa (`+` no lugar de `%20`, espaço depois da vírgula em `$orderby`, `HEAD`, 429 em HTML).

### Alterado

- Piso de `quantilica-core` sobe de 0.24.0 para 0.25.0 (política do host compartilhada entre as threads do `sync`, que o ritmo do Olinda exige), na dependência base e no extra `docs`.
- A lista de grupos de `list_datasets()` passa a incluir os 17 grupos `expectativas-*` e `juros-*`; o teste que a conferia foi atualizado. Nenhum comportamento de SCR, ESTBAN, COSIF ou Pix mudou, além do ritmo de requisições ao host do Olinda.

## [0.7.2] - 2026-12-05

### Corrigido

- **Download descartado por geração anterior aparece como pulado.** O descarte de um arquivo cuja geração é anterior à vigente passava por sucesso no resumo do `sync`, sem o motivo. Agora a entrada sai em `skipped_items` com `geracao-descartada` (requer `quantilica-cli` 0.33 ou superior; com um host mais antigo o comportamento anterior se mantém).


### Alterado

- Piso de `quantilica-core` na dependência base sobe de 0.19.0 para 0.24.0, o mesmo do extra `docs`.

## [0.7.1] - 2026-12-01

### Alterado

- `lake`: a conversão do COSIF abre uma só conexão DuckDB (`LakeWriter.session()`, do `quantilica-analytics` 0.16.0) para todos os grupos de segmento e mês, em vez de uma conexão por grupo. O resultado gravado é o mesmo. A sessão se fecha ao fim da conversão do COSIF. O mínimo do `quantilica-analytics` passa a 0.16.0.

## [0.7.0] - 2026-11-28

### Corrigido

- **Falha de descoberta do ESTBAN e do COSIF não zera mais o grupo com saída 0.** A listagem do BCB (`conteudosite` e `Documentos/byListGuid`) registrava a falha em `DiscoveryReport.listing_errors` e ninguém a lia: com o endpoint em 5xx, o `identificador` mudado ou um formato novo, o grupo ficava sem entrada e o `sync` saía 0 com 0 arquivos, só com aviso. Agora cada falha guarda a causa (`DiscoveryReport.failures`; `group_failures(grupo)` as devolve como `item: causa`) e o `sync` conta uma falha por grupo pedido como erro `descoberta:<grupo>` (a causa na mensagem, também no `--summary-json`): sai 3 se outros grupos baixaram e 1 se nada baixou, com uma linha em ERROR com o grupo e a causa. Contam como falha: `conteudosite` fora do ar ou sem `tronco`/`guidLista`; listagem de uma pasta com erro HTTP ou fora do formato `{"conteudo": [...]}`; pasta com arquivos em que nenhum tem período identificável (formato novo); grupo cujas pastas responderam todas sem arquivo; e ESTBAN/COSIF pedidos com a descoberta desligada (`BCB_DISCOVER=0`), que não têm catálogo estático. Pasta isolada que responde válida e sem item continua sendo só aviso (a fonte não tem arquivo ali). O erro só vale para os grupos pedidos (`--from-plan` não lista, e não conta). `sync --dry-run` registra a falha em ERROR, mas o código de saída dele não muda. O `check` sai com 1 (e não grava o plano de `--out`) quando um grupo pedido falhou na descoberta: na coleta em modo de plano o `check` e o `sync --from-plan` são processos separados e o segundo não lista grupo, então só o `check` pode levar a falha ao código de saída; sem plano, quem opera cai no `sync` completo, que conta `descoberta:<grupo>` e sai 3 ou 1.
- **Download descartado por geração anterior não se repete todo dia.** O descarte (0.6.2) apagava o arquivo e o sidecar do manifesto; o servidor segue servindo a geração antiga com o mesmo `Last-Modified`, então o nome com o carimbo do dia seguinte não existia e o frescor baixava de novo, e descartava de novo, a cada execução. O arquivo continua saindo, mas o sidecar fica: com o arquivo ausente e o sidecar presente, o core dá o download por em dia (mesmo tamanho e `Last-Modified` não mais novo, ou mesmo `ETag`) sem recriar o arquivo. Limite: se o BCB republicar o arquivo com o mesmo `Last-Modified` e o mesmo tamanho (ou o mesmo `ETag`), a mudança não é percebida; só um `Last-Modified` mais novo ou um tamanho diferente leva a baixar de novo, e então vale a regra da geração.
- **`check`: motivo `geracao-descartada`.** Quando o arquivo do carimbo não existe, o sidecar dá o frescor por em dia e há uma versão anterior do mesmo arquivo (isto é, a geração foi descartada), o plano do `check` traz `skip-up-to-date` com o motivo `geracao-descartada` no lugar de `manifest-fresh`. Quem consome o plano e o reclassifica por histórico pode tratar o motivo como decisão de política e manter o `skip`; quem não o conhece o trata como qualquer `skip-up-to-date`, como antes.
- O cliente de descoberta (`BcbMicrodadosClient`) usa o cliente padrão do host quando ele está instalado (respeita `QUANTILICA_HTTP_*`, `QUANTILICA_SSL_VERIFY` e o bundle de CA) e, sem o host, um cliente do core com a verificação TLS lida do ambiente. Antes era um `HttpClient()` sem nada disso.

### Removido

- `BcbMicrodadosClient.download_file`: chamava `download_with_manifest` com `manifest_path=` (que não existe) e sem `source_id`, `dataset_id` e `producer`, isto é, `TypeError` certo na chamada real; o teste mockava o método. Nada a usava: o download é do `sync` do host.

### Adicionado

- Testes: descoberta com falha x pasta vazia válida x formato novo x grupo sem arquivo; `sync` com falha de descoberta (saída 1 e 3, `--summary-json`, apelido de grupo, grupo não pedido); cliente padrão do host e plano B sem o host; frescor depois do descarte por geração com transporte simulado, sem mock do core.

## [0.6.2] - 2026-11-24

### Corrigido

- **ESTBAN: a troca de formato do bruto não deixa mais um Parquet duplicado.** O BCB republicou meses antigos (`2022-12`, `2023-01`, `2023-07`) como ZIP, com o mesmo conteúdo do CSV solto anterior. A chave do Parquet vem do nome do bruto e do membro (`x` para o CSV, `x__x_csv` para o membro do ZIP), então a versão nova gravava ao lado do Parquet antigo, na mesma partição, e a auditoria acusava `versao_duplicada` e `origem_superada`. Agora o conversor remove, por bruto, o Parquet por membro do mesmo bruto (mesma `file_key`, deste dataset) cuja chave o bruto vigente já não gera. A limpeza roda depois de todos os membros do bruto no lake e sem erro, e também na reexecução (em que cada membro só é pulado). Formatos gêmeos da mesma publicação (`x@D.csv` e `x@D.zip`) continuam os dois.
- **ESTBAN: membro só com o cabeçalho vira Parquet vazio, com o esquema do arquivo com linhas.** Antes era pulado, e o arquivo vigente ficava sem Parquet (`sem_parquet`) enquanto o Parquet da versão anterior seguia no lake. `data_base`, `codmun` e `codmun_ibge` saem `Int64`, como nos meses com linhas (não `String`), então `scan_parquet` e o `union_by_name` do DuckDB leem a pasta junta. Sem linhas não há `data_base`: a partição vem do `AAAAMM` do nome do membro e, na falta dele, do nome do bruto; sem data em nenhum dos dois é erro (não cai mais em `ano=2000`).
- **Download com data de geração anterior à da versão vigente é descartado (ESTBAN e COSIF).** O nome do bruto leva o carimbo do `Last-Modified` do servidor e a versão de carimbo mais novo é a vigente. Em 23/11/2026 o BCB sobrescreveu em lote arquivos de meses antigos com gerações anteriores às que já estavam no bruto (`Data de geracao dos dados` de 2023-10-16 contra 2024-03-21, por exemplo; um deles só com o cabeçalho), e a versão mais velha virava a vigente. O fetcher compara a linha `Data de geracao dos dados` do arquivo baixado com a da versão vigente do mesmo arquivo e descarta o download (e o sidecar do manifesto) se for anterior, com aviso no log. Sem a data em qualquer das duas, vale o download. Enquanto o servidor seguir servindo a geração antiga, o arquivo é baixado e descartado a cada execução.

## [0.6.1] - 2026-11-19

### Alterado

- **Build do lake sem mudança não lê o bruto.** O sha256 vem do sidecar `.manifest.json` (`quantilica.analytics.lake.sha256_file`), e o que já está no lake com o mesmo sha256 é pulado antes de transcodificar o membro ou ler o JSON: `scr`, `estban_*` e os datasets do Olinda conferem o rodapé do Parquet em qualquer partição `ano=/mes=` (a partição só se conheceria lendo os dados); o `cosif` confere os membros e `is_current_group` de cada arquivo agrupado sem espiar o início de cada membro. Continuam abertos o índice dos ZIPs e, no `cosif`, o início do membro que não deixa registro no lake (mês sem dados). Uma tarefa `scr` não abre mais os brutos do `estban`, e os sidecars de manifesto são ignorados logo na descoberta.
- **Revisão de layout do conversor.** `LAYOUT_REVISION` (1 hoje) cobre `scr`, `estban_*` e o Olinda, cujo Parquet só guardava o sha256 do bruto: a regra que deriva `ano`/`mes` não era conferida pelo build sem mudança. Subir a constante grava a revisão no rodapé (versão de contrato) e reconverte uma vez o que foi gravado com outra; na revisão 1 nada muda no lake. No `cosif`, a nota junto de `COSIF_CONVERTER_VERSION` diz quando subi-la (mudança de segmento, mês, esquema ou nome do grupo).
- Piso do `quantilica-analytics` em 0.14.0 (sha256 pelo sidecar).

### Corrigido

- O atalho que dá um CSV solto por convertido sem abri-lo valia também para ZIP: um Parquet gravado com a chave do próprio ZIP (layout anterior) e o sha256 dele fazia o build pular os membros ainda não convertidos. Agora só vale para `.csv`/`.txt`, e um erro de E/S ao calcular o sha256 cai no caminho normal (erro da tarefa) em vez de derrubar o `convert`.
- CI e infraestrutura alinhados ao template (fetcher-template v0.2.1).

## [0.6.0] - 2026-11-16
### Alterado
- **Quebra de layout no lake (só o dataset `cosif`): um Parquet por segmento e mês, em `segmento=/ano=/mes=`.** Os outros datasets não mudam. Antes e depois, em `bcb-microdados/cosif/`:
  - antes: `segmento=bancos/ano=2024/cosif_bancos_2024-12__202412bancos.parquet` (um Parquet por arquivo CSV de cada ZIP, todos os meses do ano na mesma pasta);
  - depois: `segmento=bancos/ano=2024/mes=12/cosif_bancos_202412.parquet` (um por segmento e mês, escrito por `LakeWriter.write_group`; `mes` é texto de 2 dígitos).
  - Os CSVs do mesmo segmento e mês no ZIP, quando têm as mesmas colunas, viram um Parquet só. Se as colunas diferem entre eles, cada conjunto de colunas fica no seu Parquet (`cosif_<segmento>_<AAAAMM>-v2.parquet`...), sem misturar esquemas, e um aviso é registrado no log.
  - Cada linha ganha a coluna `_origem` (o arquivo de origem) e o rodapé do Parquet lista os arquivos (`quantilica.members`, com sha256 e linhas de cada um). `segmento` e `ano` continuam vindo das pastas; `mes` é nova.
  - O segmento e o mês de cada arquivo vêm do início dele (a primeira linha de dados, como antes), lido antes de decidir o grupo: um ZIP que já está no lake não é decodificado de novo. Um arquivo que mudou reescreve o Parquet do mês, mas só ele é decodificado.
  - Na reconversão, o Parquet antigo de cada arquivo (`segmento=X/ano=AAAA/<chave>.parquet`) é apagado depois que o do mês é publicado, só se for deste dataset e não agrupado; um Parquet antigo cujo ZIP já não está no bruto fica no lake (o grupo não tem as linhas dele) e deve ser apagado à mão. O grupo de um mês é a lista completa de arquivos do bruto: um ZIP que sai do bruto sai do Parquet. Se algum ZIP não puder ser lido, nada é descartado nessa execução.
  - `ConvertResult.converted` e `skipped` continuam contando arquivos CSV; cada mensagem de erro do cosif começa por `Erro ao converter COSIF <grupo>` (ou o arquivo, se o erro for na leitura).
  - O que sobrar do layout antigo (`segmento=/ano=/<chave>.parquet`) ao fim de `convert` é listado em `ConvertResult.errors`, com o caminho; nada além do que a migração substitui é apagado.
  - Um arquivo CSV com mais de uma `data_base` (mês) é erro: ele não é gravado no mês da primeira linha, e o grupo daquele mês não é escrito (a mensagem cita o arquivo e os meses encontrados).
  - Um arquivo `.zip` sem a assinatura `PK` (vazio, ou uma página HTML no lugar) do cosif passa a ser erro em `errors`, em vez de ignorado; nessa execução, nenhum grupo descarta arquivos ausentes (`prune=False`).
- O conversor registra `contract_version` (1) e `converter_version` ("1") em cada arquivo do grupo; mudar a leitura do cosif e subir uma delas reconverte o mês.
- Exige `quantilica-analytics>=0.12.0` no extra `analysis` (`write_group`).
- Documentação dos dados do `cosif`: partições, coluna `mes` e `_origem`.

### Adicionado
- Testes de equivalência do agrupamento do cosif: o conteúdo do lake (linhas, colunas e tipos, hash do conteúdo ordenado por segmento, mês e esquema) é igual ao do conversor de um Parquet por arquivo (`tests/golden/lake_antes_do_agrupamento.json`, gerado antes da mudança), mais segunda execução sem reescrita nem decodificação, migração do layout antigo sem linhas duplicadas, `lake_audit` limpo, mudança de esquema, ZIP ilegível e `profile_from_lake` com período mensal.
- Testes: identidade do registro conferida.

### Corrigido
- CI: o pyproject declara o PyPI antes do índice Quantilica (`[[tool.uv.index]]`), e o workflow perde `--index` e `--index-strategy`. Com a estratégia padrão `first-index`, o `uv sync` só consulta o índice para o que não está no PyPI (`quantilica-analytics`) e deixa de receber o 503 intermitente que o GitHub Pages devolve a caminhos inexistentes.

## [0.5.0] - 2026-11-14

### Adicionado
- O fetcher declara os fatos da fonte (`FetcherInfo`: id canônico, apelidos, órgão, licença, página e cadência) para o registro de fetchers da Quantilica.

### Alterado
- Requer `quantilica-core>=0.19.0` (e `quantilica-cli>=0.17.0` como host).

## [0.4.1] - 2026-11-08

### Corrigido
- Pix e SCR por sub-região: um mês que a API do Olinda ainda não publicou (`value` vazio) é pulado com um aviso, em vez de contar como erro e fazer a construção do lake falhar.

## [0.4.0] - 2026-11-08

### Adicionado
- Documentação dos dados em `docs/`, conforme a norma de documentação dos dados: página, dicionário de todas as variáveis e esquema de referência para cada um dos seis datasets. Um teste a verifica.

### Alterado
- ESTBAN: nova coluna `moeda` com o padrão monetário da data-base (`Cz$` até 1988-12, `NCz$`, `Cr$`, `CR$` e `R$` a partir de 1994-07), como no COSIF. Os valores continuam na moeda da época, sem conversão.

### Corrigido
- ESTBAN por município: `AGEN_ESPERADAS` e `AGEN_PROCESSADAS` (quantidade de agências esperadas e processadas da instituição no município) viravam linhas com `verbete_codigo` `agen_esperadas` e `agen_processadas`, misturadas aos saldos. Agora são colunas inteiras de cada linha, e somas por verbete não incluem mais essas contagens.
- ESTBAN: textos (município, instituição) sem os espaços de preenchimento nas pontas.

## [0.3.3] - 2026-11-07

### Corrigido
- ESTBAN: verbetes compostos, publicados pelo BCB como uma coluna só
  (`VERBETE_141_... + VERBETE_142_...`), saíam com `verbete_codigo` igual ao primeiro código
  (`141`) e o restante do cabeçalho em `verbete_nome`. Agora o código traz todos os verbetes
  da soma (`141+142`) e o nome traz os nomes de cada um, separados por `+`. Os valores não
  mudam.

## [0.3.2] - 2026-11-07

### Corrigido
- COSIF: os meses de consórcios sem dados (2009 e 2010) trazem só uma linha com o aviso
  `NAO EXISTE DADOS PARA ESTE SEGMENTO`. Antes, essa linha virava um registro com `saldo`
  nulo e fazia `data_base` e `documento` saírem como texto, o que tornava o esquema do
  dataset incompatível entre partições. Agora esses arquivos não geram partição.

## [0.3.1] - 2026-11-06

### Corrigido
- COSIF, balancetes de conglomerados no layout de largura fixa (2007 a 2010 e parte de
  1994): `saldo` saía como texto, porque o valor vem com espaço no lugar do sinal
  (`" 0000363577595065,18"`), e o código do conglomerado (`COD.CONGLOMERADO`) saía como
  inteiro, sem os zeros à esquerda. Agora `saldo` é numérico, `cod_congl` é texto e os
  campos de texto não trazem mais os espaços de preenchimento.

## [0.3.0] - 2026-11-06

### Corrigido
- COSIF: a conversão falhava no balancete prudencial de 2026-06, cuja coluna `CNPJ`
  traz o código do conglomerado (`C0085111`) depois de milhares de linhas numéricas,
  fora da janela de inferência de tipos.

### Alterado
- COSIF e ESTBAN: identificadores agora são lidos como texto. Antes eram inteiros e
  perdiam os zeros à esquerda (`00000000` virava `0`). No COSIF, isso vale para `cnpj`,
  `agencia`, `cod_congl`, `taxonomia` e `conta`. Na ESTBAN, para `cnpj` e `agencia`.
  Partições gravadas por versões anteriores precisam ser reconvertidas (`force`) para que
  o tipo seja o mesmo em todo o dataset.

## [0.2.0] - 2026-11-04

### Adicionado
- `pix_municipio_transacoes` (TC-03): transações Pix por município, do Olinda
  `Pix_DadosAbertos`, de 2020-11 até o último mês publicado (um JSON por mês, ~5,6 mil
  linhas). O `500` de 30/10 vinha de consultar o conjunto de entidades
  (`_TransacoesPixPorMunicipio`); a *função* responde `200`:
  `TransacoesPixPorMunicipio(DataBase=@DataBase)?@DataBase='AAAAMM'&$filter=AnoMes eq AAAAMM`
  (sem o `$filter`, `DataBase` devolve todos os meses a partir dele, em ordem aleatória).
  Lake: `codigo_ibge` (7) e `uf_ibge` (2) como texto, valores `Decimal(20,2)`, contagens
  inteiras, partição `ano/mes` vinda do próprio dado.
- `scr_sub_regiao` (TC-03): SCR por UF/sub-região/modalidade do Olinda `scr_sub_regiao`
  (função `scr_sub_regiao(DataBase=@DataBase)`), 2006-01 em diante. `risco` só vem
  preenchido (`AA-C`/`D-H`) até 2024-12; de 2025-01 é nulo e de 2026-03 é `N/D`.
- A descoberta tira do fim os meses Olinda ainda vazios (`$top=1`); resposta
  inconclusiva mantém o mês e entra em `DiscoveryReport.olinda_inconclusive`.
- Arquivos Olinda têm nome estável (`<grupo>_AAAA-MM.json`, sem `@data`): o Olinda não manda
  `Last-Modified`, e o carimbo do dia faria baixar tudo de novo a cada execução.
  Use `--force` para rebaixar um mês revisado.

Sondado e não implementado (TC-03):
- `fluxo_cambial_diario`: nenhum serviço Olinda (28 nomes testados, todos 404), nada no CKAN
  do BCB fora do SGS, e as páginas `/estatisticas/fluxocambial` etc. devolvem a SPA em HTML
  (206). A única fonte máquina-a-máquina é o SGS, já coberto por `bcb-sgs-fetcher` e pelo
  pipeline `movimento_cambio_contratado`.
- `scr_carteira_cnae_rating`: o cruzamento CNAE x rating não é publicado. O `scrdata_{ano}.zip`
  (2013 e 2025 conferidos) traz `cnae_ocupacao` e `porte`, mas nenhuma coluna de risco/rating,
  e já é o dataset `scr`; o Olinda `SCR` responde `401`. O risco (`AA-C`/`D-H`) existe só em
  `scr_sub_regiao`, sem CNAE.

- ESTBAN (`municipio`, `agencia`) e COSIF (8 segmentos) de volta ao catálogo, via a
  listagem JSON interna do BCB (`conteudosite` -> `Documentos/byListGuid`), que segue
  respondendo apesar de os caminhos antigos `/estban/...` e `/cosif/...` terem virado
  a SPA (HTML). O catálogo usa sempre a `Url` da listagem (nunca monta o nome),
  deduplica por período (2025-12 tem `X.csv.zip` e `X.zip.csv.zip`) e guarda tamanho,
  data de publicação e duplicatas em `extra`. Listagem que falha é erro contado
  (`DiscoveryReport.listing_errors`), sem derrubar as demais pastas.
  `BCB_DISCOVER=0` desliga a descoberta (testes offline).
- SCR.data dirigido por HEAD: o catálogo só inclui os anos cujo `scrdata_{ano}.zip`
  existe (inclui o ano seguinte, assim que o BCB o publica); HEAD inconclusivo mantém
  o ano e é contado. O BCB não expõe listagem JSON dos ZIPs do SCR.data (a pasta `scr`
  traz só PDFs e a inadimplência por coorte).

### Corrigido
- `convert` identifica `scr_sub_regiao` e `pix_municipio_transacoes` pelo diretório do grupo, antes
  da busca por substring "scr".
- Lake (`scr`, `estban_*`, `cosif`): ZIP com varios membros perdia os membros 2..N (chave de origem so do ZIP; mesma classe do bug A1). Agora cada membro tem chave composta zip+membro, e a leitura e em streaming (transcodificacao em blocos para UTF-8 temporario, sem `ZipFile.read`), com decodificacao estrita (SCR utf-8, ESTBAN latin-1, COSIF cp1252): byte invalido e erro contado do membro, nunca U+FFFD. Reconverter com `--force` os parquets legados de ZIPs multi-membro.
- Política de frescor volta a F2 (`HEAD_FALLBACK_GET`): `REMOTE_ONLY` (F3, para fontes sem validadores) causava re-download diário de fontes com Last-Modified/ETag, porque descartava o Last-Modified e o nome do arquivo caía em `@hoje`.

### Alterado
- Grupos `estban` e `cosif` removidos: os endpoints `/estban/...` e `/cosif/...`
  passaram a devolver a SPA do BCB (HTML em vez de ZIP). O grupo `scr`
  continua íntegro e é o único com URL pública estável.

## [0.1.0] - 2026-11-01

### Adicionado
- Versão inicial do pacote `bcb-microdados-fetcher` (`quantilica bcb-microdados`).
- Suporte a `list`, `check`, `sync` e verificação de frescor via SDK `FetcherApp`.

- Conversor Universal Hive Parquet Lake com `DatasetSpec` em `lake.py`.

