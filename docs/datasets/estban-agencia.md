---
dataset:
  id: estban-agencia
  colecao: estban
  fonte: bcb-microdados
  titulo: ESTBAN por agência
  resumo: Estatística Bancária Mensal, saldos de cada verbete por agência bancária, em formato longo.
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios
  licenca: "Não declarada na página da ESTBAN. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: mensal; publicação trimestral desde o Comunicado 44.132/2025, e cada publicação reabrange os últimos seis meses
  cobertura: {inicio: 1988-07, fim: em-curso}
  unidade: saldo de um verbete da ESTBAN de uma agência bancária, numa data-base
  granularidade: {espacial: agência (com município e UF), temporal: mês}
  formato_bruto: ZIP com um CSV por mês (documento 4500), separado por ponto e vírgula, latin-1, duas linhas de preâmbulo e uma coluna por verbete (formato largo)
  lake: {estado: convertido, particoes: [ano, mes], chave: [competencia, cnpj_agencia, codigo_verbete], colunas: 12}
  unidades_de_medida:
    valor: moeda da data-base (coluna moeda), sem centavos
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

# ESTBAN por agência

## Resumo

A versão por agência da Estatística Bancária Mensal (ESTBAN) traz os mesmos verbetes da [ESTBAN por município](estban-municipio.md), mas abertos por agência: cada linha é o saldo de um verbete em uma agência, identificada pelo CNPJ completo. Serve para estudar a rede de agências, a concentração bancária local e a distribuição do crédito e da captação dentro dos municípios.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/estban-agencia` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios |
| Licença | Não declarada na página da ESTBAN. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | mensal; publicação trimestral desde o Comunicado 44.132/2025, e cada publicação reabrange os últimos seis meses |
| Cobertura | 1988-07 a em-curso |
| Unidade (uma linha) | saldo de um verbete da ESTBAN de uma agência bancária, numa data-base |
| Granularidade | espacial: agência (com município e UF); temporal: mês |
| Formato bruto | ZIP com um CSV por mês (documento 4500), separado por ponto e vírgula, latin-1, duas linhas de preâmbulo e uma coluna por verbete (formato largo) |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `competencia`, `cnpj_agencia`, `codigo_verbete` |
| Colunas | 12 |
| Unidades de medida | `valor`: moeda da data-base (coluna moeda), sem centavos; `competencia`: AAAAMM; `codigo_municipio_bcb`: código de município do BCB; `codigo_municipio_ibge`: código IBGE de município (7 dígitos) |
| Dados pessoais | nenhum |
| Eras | 1989-01: valores em cruzado novo (NCz$); antes, cruzado (Cz$); 1990-03: valores em cruzeiro (Cr$); 1993-08: valores em cruzeiro real (CR$); 1994-07: valores em real (R$); 2022-07: 12 verbetes deixam de ser publicados; 167+168 passa a 167 e 461+462+463+467+468 passa a 461+467+468 |
| Revisado em | 2026-11-07 |
| Versão do fetcher | 0.9.0 |

## Origem e coleta

- O fetcher lista os arquivos pela API de conteúdo do site do BCB (identificador `estatistica_bancaria_estban`, pasta `agencia`) e baixa a `Url` informada.
- Na fonte, cada mês é um ZIP com um CSV de preâmbulo de duas linhas e cabeçalho `#DATA_BASE`; a coluna `AGENCIA` vem com um apóstrofo na frente (`'00000000517569`). No bruto, o fetcher grava `estban-agencia/estban-agencia_<AAAA-MM>@<AAAAMMDD>.zip`.
- Cada publicação reabrange os últimos seis meses; o lake converte a versão mais recente de cada mês.
- Em 2026-11-06, o fetcher tinha coletado 456 arquivos por agência; o mais recente é de 2026-06.

## Conteúdo

- Uma linha por agência, data-base e verbete. Em 2026-06 são 13.119 agências e 45 verbetes (conferido em 2026-11-07).
- Os verbetes e suas mudanças são os mesmos da ESTBAN por município; a tabela completa está em [estban-municipio](estban-municipio.md#conteúdo).
- Diferente do arquivo por município, não há contagem de agências (`AGEN_ESPERADAS`, `AGEN_PROCESSADAS`), e o verbete `153` tem valores até 2022-06.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `competencia` | `#DATA_BASE` / `DATA_BASE` | data | Mês da data-base, como primeiro dia do mês. Coincide com as partições ano e mes. | — | — |
| `sigla_uf` | `UF` | texto | Sigla da UF do município. Nula nas linhas da fonte sem município informado. | — | — |
| `codigo_municipio_bcb` | `CODMUN` | texto | Código do município no cadastro do BCB (4 ou 5 dígitos), diferente do código do IBGE. Nulo nas linhas sem município informado. | — | — |
| `nome_municipio` | `MUNICIPIO` | texto | Nome do município, como a fonte publica (maiúsculas, sem acento). Nulo nas linhas sem município informado. | — | — |
| `cnpj_basico` | `CNPJ` | texto | CNPJ básico (8 primeiros dígitos) da instituição financeira, com zeros à esquerda; 00000000 é o Banco do Brasil. | — | — |
| `nome_instituicao` | `NOME_INSTITUICAO` | texto | Nome da instituição financeira, como a fonte publica. | — | — |
| `cnpj_agencia` | `AGENCIA` | texto | CNPJ completo da agência (14 dígitos, sem máscara): o CNPJ básico da instituição mais a ordem e o dígito verificador da agência. Tem nome próprio porque cnpj_basico já guarda o CNPJ da instituição. A fonte o chama de AGENCIA e antepõe um apóstrofo, que o conversor retira. | — | — |
| `codigo_municipio_ibge` | `CODMUN_IBGE` | texto | Código do município no IBGE (7 dígitos). Nulo nas linhas sem município informado e nos municípios que a fonte não casou com o IBGE. | — | — |
| `codigo_verbete` | `codigo_verbete` | texto | Código do verbete do ESTBAN (três dígitos, como 110 ou 160); um verbete composto junta os códigos com +, como 141+142. Coluna derivada do cabeçalho da fonte. | — | — |
| `nome_verbete` | `nome_verbete` | texto | Nome do verbete como o cabeçalho da fonte o abrevia (em minúsculas, com underscore), por exemplo disponibilidades ou operacoes_de_credito. Coluna derivada do cabeçalho da fonte; nulo/vazio nas linhas de arquivo sem verbetes. | — | — |
| `valor` | `valor` | decimal | Saldo do verbete, em unidades inteiras da moeda vigente na data-base (simbolo_moeda). Pode ser negativo. Nulo quando a fonte deixa o campo em branco. | — | — |
| `simbolo_moeda` | `simbolo_moeda` | texto | Símbolo da moeda vigente na data-base: Cz$ (até 1988-12), NCz$ (até 1990-02), Cr$ (até 1993-07), CR$ (até 1994-06) e R$ depois. Coluna derivada da data-base. | — | — |

## No lake

- Dataset `bcb-microdados/estban-agencia`, particionado por `ano` e `mes`; um Parquet por mês.
- O Parquet é tipado pelo contrato de colunas `contratos/estban-agencia.columns.toml` (versão 2): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- O formato largo da fonte (uma coluna por verbete) vira formato longo: `codigo_verbete`, `nome_verbete` e `valor`.
- `competencia` é data (o primeiro dia do mês da data-base); `valor` é decimal exato de 20 dígitos sem casas (`decimal(20,0)`), na moeda da época (`simbolo_moeda`); `cnpj_basico`, `codigo_municipio_bcb` e `codigo_municipio_ibge` são texto (preservam zeros à esquerda).
- `cnpj_agencia` (a coluna `AGENCIA` da fonte) perde o apóstrofo inicial e fica como texto de 14 dígitos: é o CNPJ completo da agência.
- Textos perdem os espaços de preenchimento (`"COMERCINHO      "` vira `"COMERCINHO"`).
- `simbolo_moeda` é acrescentada a partir da data-base (desde a versão 0.4.0).
- Campo de valor em branco na fonte vira nulo; um valor que não é inteiro (por exemplo com casa decimal) faz a conversão do mês falhar.
- Nomes de antes do contrato (lake anterior ao contrato de colunas, até a reconstrução do lake): `data_base` → `competencia`, `uf` → `sigla_uf`, `codmun` → `codigo_municipio_bcb`, `municipio` → `nome_municipio`, `cnpj` → `cnpj_basico`, `codmun_ibge` → `codigo_municipio_ibge`, `verbete_codigo` → `codigo_verbete`, `verbete_nome` → `nome_verbete`, `moeda` → `simbolo_moeda`, `agencia` → `cnpj_agencia`. As demais colunas mantêm o nome; os tipos também mudaram, como descrito acima.

## Cuidados de uso

- **Não some todos os verbetes.** Há verbetes de total (`399`, `899`) e de grupo (`160`, com subitens como `161`, `162` e `169`).
- **Composição muda em 2022-07**, como na ESTBAN por município: `167+168` passa a `167`, `461+462+463+467+468` passa a `461+467+468` e 12 verbetes deixam de existir.
- **Moeda da época e sem centavos.** Até 1994-06 os valores estão em Cz$, NCz$, Cr$ ou CR$, sem conversão; a coluna `simbolo_moeda` diz qual.
- **Contar agências pelo `cnpj_agencia`, não pelas linhas.** Cada agência aparece uma vez por verbete; filtre um verbete (por exemplo `399`) antes de contar.
- **Revisões.** Cada publicação reabrange os seis meses anteriores; números de meses recentes podem mudar.

## Exemplos

Número de agências por instituição em um mês:

```python
import polars as pl

ag = pl.scan_parquet(
    "lake/bcb-microdados/estban-agencia/**/*.parquet", hive_partitioning=True
)
agencias = (
    ag.filter(
        (pl.col("competencia") == pl.date(2025, 6, 1))
        & (pl.col("codigo_verbete") == "399")
    )
    .group_by("cnpj_basico", "nome_instituicao")
    .agg(pl.col("cnpj_agencia").n_unique().alias("agencias"))
    .sort("agencias", descending=True)
    .collect()
)
```

## Referências

- Estatística Bancária Mensal (BCB), com a descrição das colunas dos arquivos por município e por agência: https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios
- Cosif, capítulo 3, documento nº 13: https://www.bcb.gov.br/?COSIF
