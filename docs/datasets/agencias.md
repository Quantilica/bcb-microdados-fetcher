---
dataset:
  id: agencias
  fonte: bcb-microdados
  titulo: "Agências bancárias: retrato diário acumulado"
  resumo: "Cadastro das agências e dependências das instituições financeiras, com CNPJ, endereço, município IBGE, CEP e data de início, um retrato por data da posição, acumulado a partir da primeira coleta."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "retrato diário; a fonte só publica a posição vigente (hoje com um a dois dias de atraso) e o lake acumula um retrato por data coletada; dia sem coleta fica sem retrato"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "uma agência (ou dependência) numa data da posição"
  granularidade: {espacial: município, temporal: dia (retrato, com lacunas nos dias sem coleta)}
  formato_bruto: "JSON da API OData Olinda (Informes_Agencias v1, conjunto de entidades Agencias), um arquivo por data da posição (agencias_AAAA-MM-DD@AAAAMMDD.json)"
  lake: {estado: convertido, particoes: [ano, mes], chave: [cnpj_basico, cnpj_sequencial, cnpj_digito_verificador, codigo_compe, codigo_municipio_ibge, data_posicao], colunas: 19}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Agências bancárias: retrato diário

## Resumo

Cadastro das agências e dependências das instituições financeiras, com CNPJ, endereço, município IBGE, CEP e data de início, um retrato por data da posição, acumulado a partir da primeira coleta.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/agencias` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | retrato diário; a fonte só publica a posição vigente (hoje com um a dois dias de atraso) e o lake acumula um retrato por data coletada; dia sem coleta fica sem retrato |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | uma agência (ou dependência) numa data da posição |
| Granularidade | espacial: município; temporal: dia (retrato, com lacunas nos dias sem coleta) |
| Formato bruto | JSON da API OData Olinda (Informes_Agencias v1, conjunto de entidades Agencias), um arquivo por data da posição (agencias_AAAA-MM-DD@AAAAMMDD.json) |
| Estado no lake | convertido |
| Partições | `ano`, `mes` |
| Chave | `cnpj_basico`, `cnpj_sequencial`, `cnpj_digito_verificador`, `codigo_compe`, `codigo_municipio_ibge`, `data_posicao` |
| Colunas | 19 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `Agencias` do serviço Olinda `Informes_Agencias` v1 numa única requisição (`$top=100000`; cerca de 13,4 mil linhas e 6,4 MB). O serviço só publica a **posição vigente** (coluna `Posicao`, um a dois dias atrás de hoje): `$filter` por outra data volta vazio e não há histórico. Quem não coleta num dia não recupera o retrato daquele dia.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`. O fetcher consulta no máximo uma vez por dia e **grava um arquivo do bruto por data da posição**, com a data lida da própria resposta (`Posicao`), nunca do relógio: `agencias/agencias_2026-12-24@20261225.json` é o retrato da posição de 24/12/2026 coletado em 25/12/2026. O token `AAAA-MM-DD` é o de data diária da gramática do identificador; o carimbo `@AAAAMMDD` é o dia da coleta que gravou aquela versão.
- Três casos: (1) a fonte ainda publica a posição que já está no bruto, com o mesmo conteúdo: **nada é gravado** (só a verificação do dia no sidecar); (2) posição nova: arquivo novo, e os anteriores ficam como estão; (3) a mesma posição republicada com conteúdo diferente: **versão nova daquele dia** (outro carimbo; a anterior fica no bruto e o lake converte a vigente, a de maior carimbo).
- Uma resposta vazia, ou com menos de 80% das linhas do retrato mais recente guardado, é recusada (`o arquivo foi mantido`); uma resposta com mais de uma `Posicao`, com data ilegível ou posterior a hoje também, e nada é gravado.
- Custo do acúmulo: cada posição nova é um JSON de 6 a 7 MB no bruto, cerca de 2,3 GB por ano se a coleta for diária. O lake guarda o mesmo retrato em Parquet com cerca de 650 KB (ver "No lake").

## Conteúdo

- Cobertura real em 2026-12-25: 13.407 linhas (agências e dependências) na posição de 2026-12-24; o retrato de 2026-12-23 tinha 13.409.
- Uma linha por agência ou dependência numa data da posição, identificada pelo CNPJ completo (`cnpj_basico`, `cnpj_sequencial`, `cnpj_digito_verificador`) mais `data_posicao`; não há repetição de CNPJ dentro de um retrato (conferido nos de 23 e 24/12/2026).
- Cada arquivo traz uma `data_posicao` só (todas as linhas), a mesma da data do nome do arquivo e da partição: o conversor recusa o arquivo cuja coluna `Posicao` difira da data do nome.

## Variáveis

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `cnpj_basico` | `CnpjBase` | texto | Oito primeiros dígitos do CNPJ da instituição (a raiz, igual para todas as agências dela), com os zeros à esquerda. | — | — |
| `cnpj_sequencial` | `CnpjSequencial` | texto | Quatro dígitos do CNPJ que identificam o estabelecimento dentro da instituição (0001 é a matriz), com os zeros à esquerda. | — | — |
| `cnpj_digito_verificador` | `CnpjDv` | texto | Dois dígitos verificadores do CNPJ da agência. | — | — |
| `nome_instituicao` | `NomeIf` | texto | Nome da instituição financeira dona da agência, como a fonte publica. | — | — |
| `nome_segmento` | `Segmento` | texto | Segmento da instituição no sistema financeiro (Banco Múltiplo, Caixa Econômica Federal, Sociedade de Crédito Direto e outros), como a fonte publica. | — | — |
| `codigo_compe` | `CodigoCompe` | texto | Código de compensação da agência (cinco dígitos, com os zeros à esquerda). Nulo nas dependências que não têm código de compensação. | — | — |
| `nome_agencia` | `NomeAgencia` | texto | Nome da agência, como a fonte publica (MATRIZ ou o nome da localidade). Nulo em poucas linhas. | — | — |
| `endereco` | `Endereco` | texto | Logradouro da agência, como a fonte publica. | — | — |
| `numero_endereco` | `Numero` | texto | Número do endereço, texto livre como a fonte publica. Nulo quando a fonte não traz (a maioria das linhas). | — | — |
| `complemento_endereco` | `Complemento` | texto | Complemento do endereço, texto livre. Nulo quando a fonte não traz. | — | — |
| `bairro` | `Bairro` | texto | Bairro, como a fonte publica. | — | — |
| `cep` | `Cep` | texto | CEP do endereço, com a máscara da fonte (NNNNN-NNN). | — | — |
| `codigo_municipio_ibge` | `MunicipioIbge` | texto | Código IBGE do município da agência (7 dígitos). Junta com `ibge-referencia/municipios` (`codigo_municipio_ibge`). | — | — |
| `nome_municipio` | `Municipio` | texto | Nome do município, como a fonte publica (maiúsculas, sem acento). | — | — |
| `sigla_uf` | `UF` | texto | Sigla da UF da agência. | — | — |
| `data_inicio_atividade` | `DataInicio` | data | Data em que a agência começou a funcionar. | — | — |
| `ddd` | `DDD` | texto | DDD do telefone da agência (dois dígitos). Nulo quando a fonte não traz. | — | — |
| `telefone` | `Telefone` | texto | Telefone da agência, sem o DDD, como a fonte publica. Nulo quando a fonte não traz. | — | — |
| `data_posicao` | `Posicao` | data | Data do retrato: a posição que a fonte publica nesta consulta (todas as linhas do arquivo têm a mesma). Chega com dois dias de atraso, em média. | — | — |

## No lake

- Dataset `bcb-microdados/agencias`, **particionado por `ano` e `mes` da data da posição** (`ano=2026/mes=12/agencias_2026-12-24.parquet`; o mês não leva zero à esquerda: `mes=1`). Cada arquivo de posição do bruto vira **um Parquet**, e `data_posicao` (`date`) está em toda linha. O conversor particiona pelo arquivo, não pelo valor da linha (limite do `LakeWriter`), por isso o arquivo do bruto é um por posição.
- Converter um dia novo grava só o Parquet dele: os dias antigos são conferidos pelo sha256 do bruto e pulados. Uma versão nova da mesma posição troca só o Parquet daquele dia.
- O Parquet é tipado pelo contrato de colunas `contratos/agencias.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- **Crescimento**: cerca de 13,4 mil linhas por dia. Medido em 2026-12-25, o Parquet de um dia tem cerca de 650 KB (13.407 linhas); como cada dia é um arquivo e o Parquet não deduplica entre arquivos, o tamanho é linear: por volta de 235 MB por ano com coleta diária (365 retratos, 4,9 milhões de linhas) e 165 MB se só houver posição em dia útil.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Retratos acumulados e dias sem coleta

- **O que é uma lacuna.** A fonte não guarda histórico: o retrato de um dia só existe para quem coletou enquanto ele era a posição vigente. Um dia em que a coleta não rodou (a máquina desligada, a fonte fora do ar, uma falha que ninguém viu) fica **sem retrato para sempre**; não há como recuperá-lo depois. A série de `data_posicao` tem, portanto, buracos, e o buraco não é erro do dataset.
- **O que o `check` e o `sync` fazem.** Nada procura a data que falta: o `check` e o `sync` consultam a fonte uma vez por dia, gravam a posição que ela publica e seguem. Uma lacuna antiga não é erro, não deixa o `check` pendente e não faz o `sync` voltar atrás; depois de três dias sem coleta, a coleta seguinte grava a posição vigente e os dias do meio ficam sem retrato.
- **Nem toda data ausente é falha de coleta.** Se a fonte não publica posição em fim de semana ou feriado, a data não existe na fonte e não há o que coletar. Com a série de que se dispõe ainda não se distingue uma coisa da outra: confira os dias seguidos sem posição antes de chamar de falha.
- **Como reconhecer uma lacuna.** Liste as `data_posicao` do lake e compare com o calendário (receita em Exemplos), ou olhe os nomes do bruto: `agencias_AAAA-MM-DD@...json`, um por posição, em `agencias/`. O retrato de uma data que falta não aparece depois, nem numa coleta atrasada.
- **Comparar duas datas com lacuna no meio** vale como comparação entre as duas posições (o que mudou de uma para outra), mas não diz em que dia do intervalo a mudança aconteceu. A abertura de uma agência tem data própria em `data_inicio_atividade`; o fechamento não: só aparece como a ausência da linha num retrato posterior.

## Cuidados de uso

- **É uma série de retratos, não de eventos, e só desde a primeira coleta** (2026-12 neste dataset). Para saber quando uma agência abriu use `data_inicio_atividade`; o fechamento aparece como a ausência da linha num retrato posterior (receita em Exemplos), no dia do primeiro retrato em que ela some e não no dia em que fechou.
- **Sempre filtre ou agrupe por `data_posicao`.** Ler o dataset inteiro empilha todos os retratos: a mesma agência aparece uma vez por dia coletado, e a contagem de linhas é de agência-dia, não de agências.
- **O critério de inclusão não é documentado** pela fonte (agências, postos e dependências). Confira a contagem contra a ESTBAN por agência (`estban-agencia`) antes de tratá-la como universo.
- **O CNPJ vem em três colunas**: concatene `cnpj_basico`, `cnpj_sequencial` e `cnpj_digito_verificador` para o CNPJ de 14 dígitos (o `cnpj_agencia` da ESTBAN). O CEP mantém a máscara da fonte.
- **Nulos reais.** `numero_endereco` e `complemento_endereco` são vazios em boa parte das linhas; `codigo_compe` é nulo em quem não tem código de compensação (sociedades, por exemplo).

## Exemplos

```python
import polars as pl

lake = "lake/bcb-microdados"
ag = pl.scan_parquet(f"{lake}/agencias/**/*.parquet")
mun = pl.read_parquet("lake/ibge-referencia/municipios/*.parquet")

# agências por município no retrato mais recente, com o nome oficial no IBGE
ultima = ag.select(pl.col("data_posicao").max()).collect().item()
por_municipio = (
    ag.filter(pl.col("data_posicao") == ultima)
    .group_by("codigo_municipio_ibge")
    .agg(pl.len().alias("agencias"))
    .collect()
    .join(
        mun.select("codigo_municipio_ibge", "nome_municipio"),
        on="codigo_municipio_ibge",
        how="left",
    )
    .sort("agencias", descending=True)
)
```

Agências abertas e fechadas entre duas datas da posição (cada agência é o CNPJ completo; as duas datas precisam existir no lake):

```python
import datetime as dt

import polars as pl

ag = pl.scan_parquet("lake/bcb-microdados/agencias/**/*.parquet")
cnpj = ["cnpj_basico", "cnpj_sequencial", "cnpj_digito_verificador"]
inicio, fim = dt.date(2026, 12, 23), dt.date(2026, 12, 24)

dois = ag.filter(pl.col("data_posicao").is_in([inicio, fim]))
antes = dois.filter(pl.col("data_posicao") == inicio)
depois = dois.filter(pl.col("data_posicao") == fim)

# abertas: estão no retrato final e não estavam no inicial
abertas = depois.join(antes.select(cnpj), on=cnpj, how="anti").collect()
# fechadas: estavam no inicial e sumiram do final
fechadas = antes.join(depois.select(cnpj), on=cnpj, how="anti").collect()
```

"Abertas" e "fechadas" são entradas e saídas do cadastro entre as duas posições (uma agência que muda de CNPJ aparece nas duas listas); a data de início da atividade de uma aberta está em `data_inicio_atividade`. Entre 23 e 24/12/2026, nos dados reais, nenhuma agência abriu e duas fecharam.

As datas que o lake tem e as que faltam entre a primeira e a última:

```python
import polars as pl

coletadas = (
    pl.scan_parquet("lake/bcb-microdados/agencias/**/*.parquet")
    .select("data_posicao")
    .unique()
    .sort("data_posicao")
    .collect()["data_posicao"]
)
calendario = pl.date_range(coletadas.min(), coletadas.max(), interval="1d", eager=True)
sem_retrato = calendario.filter(~calendario.is_in(coletadas.implode()))
```

## Migração do retrato do ensaio

O ensaio de 2026-12-25 gravou o retrato da posição de 23/12/2026 no nome anterior, `agencias@20261225.json`. O conversor **não o lê** (o nome não tem a data da posição, e `convert` conta um erro em vez de ignorá-lo em silêncio). Para convertê-lo, renomeie o arquivo e o sidecar pela data da posição (a de `Posicao`, aqui 2026-12-23) e ajuste o campo `path` do sidecar:

```bash
cd raw/agencias
mv agencias@20261225.json agencias_2026-12-23@20261225.json
mv agencias@20261225.json.manifest.json agencias_2026-12-23@20261225.json.manifest.json
sed -i 's/"path": "agencias@20261225.json"/"path": "agencias_2026-12-23@20261225.json"/' \
  agencias_2026-12-23@20261225.json.manifest.json
```

É dado de ensaio, não de produção, e não há regra de renomeação (`renomeacoes.py` não muda).

## Referências

- Especificação do serviço Olinda `Informes_Agencias` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/$metadata
