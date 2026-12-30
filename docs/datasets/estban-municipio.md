---
dataset:
  id: estban-municipio
  colecao: estban
  fonte: bcb-microdados
  titulo: ESTBAN por município
  resumo: Estatística Bancária Mensal, saldos de cada verbete por instituição e município, em formato longo.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios
  licenca: "Não declarada na página da ESTBAN. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: mensal; publicação trimestral desde o Comunicado 44.132/2025, e cada publicação reabrange os últimos seis meses
  cobertura: {inicio: 1988-07, fim: em-curso}
  unidade: saldo de um verbete da ESTBAN de uma instituição em um município, numa data-base
  granularidade: {espacial: município, temporal: mês}
  formato_bruto: ZIP com um CSV por mês (documento 4500), separado por ponto e vírgula, latin-1, duas linhas de preâmbulo e uma coluna por verbete (formato largo)
  lake: {estado: convertido, particoes: [ano, mes], chave: [competencia, codigo_municipio_bcb, cnpj_basico, codigo_verbete], colunas: 13}
  unidades_de_medida:
    valor: moeda da data-base (coluna moeda), sem centavos
    quantidade_agencias_esperadas: agências
    quantidade_agencias_processadas: agências
    competencia: AAAAMM
    codigo_municipio_bcb: código de município do BCB
    codigo_municipio_ibge: código IBGE de município (7 dígitos)
  dados_pessoais: nenhum
  eras:
    - {desde: 1989-01, mudanca: "valores em cruzado novo (NCz$); antes, cruzado (Cz$)"}
    - {desde: 1990-03, mudanca: "valores em cruzeiro (Cr$)"}
    - {desde: 1993-08, mudanca: "valores em cruzeiro real (CR$)"}
    - {desde: 1994-07, mudanca: "valores em real (R$)"}
    - {desde: 2022-07, mudanca: "12 verbetes deixam de ser publicados; 167+168 passa a 167 e 461+462+463+467+468 passa a 461+467+468"}
  revisado_em: 2026-11-07
  versao_fetcher: 0.9.0
---

# ESTBAN por município

## Resumo

A Estatística Bancária Mensal (ESTBAN) é um subsistema estatístico do Cosif (documentos 4500, mensal, e 4510, global). Cada verbete agrega contas do balancete 4010, e o BCB publica os saldos abertos por instituição e município. É a principal fonte pública para ver onde estão o crédito, a poupança e os depósitos bancários no território, mês a mês, desde 1988.

Este dataset traz os arquivos por município em formato longo: uma linha por instituição, município, data-base e verbete. A versão por agência está em [`estban-agencia`](estban-agencia.md).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/estban-municipio` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios |
| Licença | Não declarada na página da ESTBAN. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal; publicação trimestral desde o Comunicado 44.132/2025, e cada publicação reabrange os últimos seis meses |
| Cobertura | 1988-07 a em-curso |
| Unidade (uma linha) | saldo de um verbete da ESTBAN de uma instituição em um município, numa data-base |
| Granularidade | espacial: município; temporal: mês |
| Formato bruto | ZIP com um CSV por mês (documento 4500), separado por ponto e vírgula, latin-1, duas linhas de preâmbulo e uma coluna por verbete (formato largo) |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `competencia`, `codigo_municipio_bcb`, `cnpj_basico`, `codigo_verbete` |
| Colunas | 13 |
| Unidades de medida | `valor`: moeda da data-base (coluna moeda), sem centavos; `quantidade_agencias_esperadas`: agências; `quantidade_agencias_processadas`: agências; `competencia`: AAAAMM; `codigo_municipio_bcb`: código de município do BCB; `codigo_municipio_ibge`: código IBGE de município (7 dígitos) |
| Dados pessoais | nenhum |
| Eras | 1989-01: valores em cruzado novo (NCz$); antes, cruzado (Cz$); 1990-03: valores em cruzeiro (Cr$); 1993-08: valores em cruzeiro real (CR$); 1994-07: valores em real (R$); 2022-07: 12 verbetes deixam de ser publicados; 167+168 passa a 167 e 461+462+463+467+468 passa a 461+467+468 |
| Revisado em | 2026-11-07 |
| Versão do fetcher | 0.9.0 |

## Origem e coleta

- O fetcher lista os arquivos pela API de conteúdo do site do BCB (identificador `estatistica_bancaria_estban`, pasta `municipio`) e baixa a `Url` informada. Os endereços antigos `/estban/...` passaram a devolver a página do site em HTML.
- Na fonte, cada mês é um ZIP com um CSV que começa com duas linhas de preâmbulo (`ESTBAN (Documento 4500) por municipio` e a data de geração) e o cabeçalho com `#DATA_BASE`. No bruto, o fetcher grava `estban-municipio/estban-municipio_<AAAA-MM>@<AAAAMMDD>.zip`, em que o sufixo é a data da coleta.
- Cada publicação reabrange os últimos seis meses; um mês pode ser baixado mais de uma vez, com conteúdo revisto. O lake converte a versão mais recente.

## Conteúdo

- Uma linha por instituição, município, data-base e verbete, com o saldo do verbete. Instituições aparecem nos municípios onde têm agências.
- Cobertura no lake: 456 meses contínuos, de 1988-07 a 2026-06 (conferido em 2026-11-07); 270,9 milhões de linhas.
- Segundo o BCB, os saldos estão na moeda corrente da data-base, sem centavos, e incluem junho e dezembro.
- Alguns verbetes são publicados somados, para respeitar a regra de divulgação até o nível 3 do Cosif; o cabeçalho da fonte indica a soma (`VERBETE_141_... + VERBETE_142_...`), e o lake guarda `141+142` em `codigo_verbete`.

Verbetes no lake (códigos de `codigo_verbete`, nomes de `nome_verbete`, normalizados a partir do cabeçalho da fonte):

| Verbete | Nome | Período |
|---|---|---|
| `110` | `encaixe` | todo |
| `111` | `caixa` | todo |
| `112` | `depositos_bancarios` | todo |
| `113` | `bacen_reserv_banc_em_especie` | todo |
| `114` | `aplic_temporarias_em_ouro` | 1988-07 a 2022-06 |
| `120` | `aplic_interfinanc_de_liquidez` | todo |
| `130` | `tit_e_val_mob_e_inst_fin_deriv` | todo |
| `140` | `rel_interfinanc_e_interdepend` | todo |
| `141+142` | `correspondentes_no_exterior+correspondentes_no_pais` | todo |
| `143` | `depend_matriz_e_congeneres_no_exterior_em` | 1988-07 a 2022-06 |
| `144+145+146+147+152` | `cobranca_em_transito+ordens_de_pagamento+val_ligadas_e_terc_em_transito+dependencias_no_pais+suprimentos_interdependencias` | todo |
| `153` | `relacoes_com_a_carteira_de_cambio_e_de_desenvol` | 1988-07 a 2022-06 |
| `158` | `outr_rel_interf_e_interdepend` | todo |
| `160` | `operacoes_de_credito` | todo |
| `161` | `empres_e_tit_descontados` | todo |
| `162` | `financiamentos` | todo |
| `163` | `fin_rurais_agricul_cust_invest` | todo |
| `164` | `fin_rurais_pecuar_cust_invest` | 1988-07 a 2022-06 |
| `165` | `fin_rurais_agricul_comercializ` | 1988-07 a 2022-06 |
| `166` | `fin_rurais_pecuaria_comercializ` | 1988-07 a 2022-06 |
| `167` | `financiamentos_agroindustriais` | 2022-07 em diante |
| `167+168` | `financiamentos_agroindustriais+rendas_a_apropriar_financ...` | 1988-07 a 2022-06 |
| `169` | `financiamentos_imobiliarios` | todo |
| `171` | `outras_operacoes_de_credito` | todo |
| `172` | `outros_creditos` | todo |
| `173` | `creditos_em_liquidacao` | 1988-07 a 2022-06 |
| `174` | `prov_p_oper_creditos` | todo |
| `176` | `operacoes_especiais` | todo |
| `180` | `arrendamento_mercantil` | todo |
| `184` | `prov_p_oper_arr_mercantil` | todo |
| `190` | `outros_valores_e_bens` | todo |
| `200` | `permanente` | todo |
| `300` | `contas_de_compensacao` | 1988-07 a 2022-06 |
| `399` | `total_do_ativo` | todo |
| `401+402+403+404+411+412+413+414+415+416+417+418+419` | `servicos_publicos+atividades_empresariais+especiais_do_tesouro_nacional+...` (13 verbetes) | todo |
| `420` | `depositos_de_poupanca` | todo |
| `430` | `depositos_interifnanceiros` | todo |
| `431` | `depositos_interfinanceiros` | todo |
| `432` | `depositos_a_prazo` | todo |
| `433` | `captaceos_no_mercado_aberto` | todo |
| `440` | `rel_interfinanc_e_interdepend` | todo |
| `441+442` | `correspondentes_no_exterior+correspondentes_no_pais` | todo |
| `443` | `dependencias_matriz_e_congeneres_no_exterior` | 1988-07 a 2022-06 |
| `444+445+446+447+456+458` | cobranca_em_transito+ordens_de_pagamento+... (6 verbetes) | todo |
| `457` | `relacoes_com_a_carteira_de_cambio_e_de_desenvolv` | 1988-07 a 2022-06 |
| `460` | `obrig_por_emp_e_repasses` | todo |
| `461+462+463+467+468` | `banco_central_assistencia_financeira+redesconto+refinan...` | 1988-07 a 2022-06 |
| `461+467+468` | `banco_central_assistencia_financeira+operacoes_especiais+...` | 2022-07 em diante |
| `470` | `inst_financeiros_derivativos` | todo |
| `480` | `obrigacoes_por_recebimento` | todo |
| `481+482+483+484+485+487` | `iof+contribuicoes_previdenciarias+tributos_estad_e_municipais+tributos_federais+fgts+demais_recebimentos` | todo |
| `486` | `pis_pasep` | 1988-07 a 2022-06 |
| `490+500` | `cheques_administrativos+outras_obrigacoes` | todo |
| `610` | `patrimonio_liquido` | todo |
| `710` | `contas_de_resultado` | todo |
| `711` | `contas_credoras` | todo |
| `712` | `contas_devedoras` | todo |
| `800` | `contas_de_compensacao` | 1988-07 a 2022-06 |
| `899` | `total_do_passivo` | todo |
A discriminação dos verbetes está no Cosif, capítulo 3, documento nº 13 (Estatística Bancária Mensal / Global); a correspondência entre contas e verbetes, no capítulo 2, coluna E.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `competencia` | `#DATA_BASE` / `DATA_BASE` | data | Mês da data-base, como primeiro dia do mês. Coincide com as partições ano e mes. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da UF do município. Nula nas linhas da fonte sem município informado. | — | — |
| `codigo_municipio_bcb` | `CODMUN` | texto | Código do município no cadastro do BCB (4 ou 5 dígitos), diferente do código do IBGE. Nulo nas linhas sem município informado. | — | — |
| `nome_municipio` | `MUNICIPIO` | texto | Nome do município, como a fonte publica (maiúsculas, sem acento). Nulo nas linhas sem município informado. | — | — |
| `cnpj_basico` | `CNPJ` | texto | CNPJ básico (8 primeiros dígitos) da instituição financeira, com zeros à esquerda; 00000000 é o Banco do Brasil. | — | — |
| `nome_instituicao` | `NOME_INSTITUICAO` | texto | Nome da instituição financeira, como a fonte publica. | — | — |
| `quantidade_agencias_esperadas` | `AGEN_ESPERADAS` | inteiro | Número de agências da instituição no município que deveriam informar o balancete naquele mês. | agências | — |
| `quantidade_agencias_processadas` | `AGEN_PROCESSADAS` | inteiro | Número de agências da instituição no município cujo balancete foi processado naquele mês. | agências | — |
| `codigo_municipio_ibge` | `CODMUN_IBGE` | texto | Código do município no IBGE (7 dígitos). Nulo nas linhas sem município informado e nos municípios que a fonte não casou com o IBGE. | — | — |
| `codigo_verbete` | `codigo_verbete` | texto | Código do verbete do ESTBAN (três dígitos, como 110 ou 160); um verbete composto junta os códigos com +, como 141+142. Coluna derivada do cabeçalho da fonte. | — | — |
| `nome_verbete` | `nome_verbete` | texto | Nome do verbete como o cabeçalho da fonte o abrevia (em minúsculas, com underscore), por exemplo disponibilidades ou operacoes_de_credito. Coluna derivada do cabeçalho da fonte; nulo/vazio nas linhas de arquivo sem verbetes. | — | — |
| `valor` | `valor` | decimal | Saldo do verbete, em unidades inteiras da moeda vigente na data-base (simbolo_moeda). Pode ser negativo. Nulo quando a fonte deixa o campo em branco. | — | — |
| `simbolo_moeda` | `simbolo_moeda` | texto | Símbolo da moeda vigente na data-base: Cz$ (até 1988-12), NCz$ (até 1990-02), Cr$ (até 1993-07), CR$ (até 1994-06) e R$ depois. Coluna derivada da data-base. | — | — |

## No lake

- Dataset `bcb-microdados/estban-municipio`, particionado por `ano` e `mes`; um Parquet por mês.
- O Parquet é tipado pelo contrato de colunas `contratos/estban-municipio.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- O formato largo da fonte (uma coluna por verbete) vira formato longo: `codigo_verbete`, `nome_verbete` e `valor`.
- `competencia` é data (o primeiro dia do mês da data-base); `valor` é decimal exato de 20 dígitos sem casas (`decimal(20,0)`), na moeda da época (`simbolo_moeda`); `cnpj_basico`, `codigo_municipio_bcb` e `codigo_municipio_ibge` são texto (preservam zeros à esquerda).
- `quantidade_agencias_esperadas` e `quantidade_agencias_processadas` são colunas de cada linha (inteiros). Até a versão 0.3.3 do fetcher elas viravam linhas com `verbete_codigo` `agen_esperadas` e `agen_processadas`; lakes convertidos com essas versões precisam de reconversão.
- Textos perdem os espaços de preenchimento (`"COMERCINHO      "` vira `"COMERCINHO"`).
- `simbolo_moeda` é acrescentada a partir da data-base (desde a versão 0.4.0).
- Campo de valor em branco na fonte vira nulo; um valor que não é inteiro (por exemplo com casa decimal) faz a conversão do mês falhar.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `data_base` → `competencia`, `uf` → `sigla_uf`, `codmun` → `codigo_municipio_bcb`, `municipio` → `nome_municipio`, `cnpj` → `cnpj_basico`, `codmun_ibge` → `codigo_municipio_ibge`, `verbete_codigo` → `codigo_verbete`, `verbete_nome` → `nome_verbete`, `moeda` → `simbolo_moeda`, `agen_esperadas` → `quantidade_agencias_esperadas`, `agen_processadas` → `quantidade_agencias_processadas`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Não some todos os verbetes.** Há verbetes de total (`399` total do ativo, `899` total do passivo) e de grupo (`160` operações de crédito, com subitens como `161`, `162` e `169`). Escolha os verbetes da análise.
- **Composição muda em 2022-07.** `167+168` passa a `167` e `461+462+463+467+468` passa a `461+467+468`; 12 verbetes deixam de existir (veja a tabela). Séries longas desses códigos precisam de ajuste.
- **Moeda da época e sem centavos.** Até 1994-06 os valores estão em Cz$, NCz$, Cr$ ou CR$, sem conversão nem correção monetária; a coluna `simbolo_moeda` diz qual. Os valores são inteiros.
- **Verbete 153 vem sempre vazio** no arquivo por município (até 2022-06, quando deixa de existir). No arquivo por agência ele tem valores.
- **Valores vazios.** Cerca de 0,85% das linhas de cada verbete têm `valor` nulo, porque a fonte veio vazia (39.544 de 4.675.403 por verbete, conferido em 2026-11-07).
- **Dois códigos de município.** `codigo_municipio_bcb` é o código interno do BCB; para cruzar com IBGE use `codigo_municipio_ibge`, que falta em cerca de 1% das linhas.
- **Salto em 2026-04 na própria fonte.** O crédito somado (`160`) passa de R$ 7,1 tri em 2026-03 para R$ 12,5 tri em 2026-04. O CSV do BCB mostra, por exemplo, o crédito do Banco do Brasil em Brasília indo de R$ 234 bi para R$ 1,5 tri de um mês para o outro. Até 2025-12 o crédito da ESTBAN ficava entre 0,82 e 0,94 do SCR.data (conferido em 2026-11-07).
- **ESTBAN × Cosif não fecha por instituição.** Em 2026-06, o crédito (`160`) dos dez maiores bancos na ESTBAN ficou entre 2,2 e 8,6 vezes o crédito no balancete 4010 do Cosif (conferido em 2026-11-07).
- **Revisões.** Cada publicação reabrange os seis meses anteriores; números de meses recentes podem mudar.
- **Nomes como na fonte.** `nome_verbete` mantém grafias do cabeçalho original, como `depositos_interifnanceiros` e `captaceos_no_mercado_aberto`.

## Exemplos

Crédito (verbete 160) e poupança (420) por UF em um mês, em R$ bilhões:

```python
import polars as pl

estban = pl.scan_parquet(
    "lake/bcb-microdados/estban-municipio/**/*.parquet", hive_partitioning=True
)
por_uf = (
    estban.filter(
        (pl.col("competencia") == pl.date(2025, 6, 1))
        & pl.col("codigo_verbete").is_in(["160", "420"])
    )
    .group_by("sigla_uf", "codigo_verbete")
    .agg((pl.col("valor").sum().cast(pl.Float64) / 1e9).alias("bi"))
    .collect()
    .pivot(on="codigo_verbete", index="sigla_uf", values="bi")
    .rename({"160": "credito_bi", "420": "poupanca_bi"})
    .sort("credito_bi", descending=True)
)
```

## Referências

- Estatística Bancária Mensal por município (BCB): https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios
- Cosif, capítulo 2 (elenco de contas, coluna E) e capítulo 3 (documento nº 13): https://www.bcb.gov.br/?COSIF
