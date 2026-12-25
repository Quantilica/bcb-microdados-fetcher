---
dataset:
  id: agencias
  fonte: bcb-microdados
  titulo: "Agências bancárias: retrato diário"
  resumo: "Cadastro das agências e dependências das instituições financeiras, com CNPJ, endereço, município IBGE, CEP e data de início, na posição do último dia publicado."
  orgao: Banco Central do Brasil (BCB)
  pagina_oficial: https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/$metadata
  licenca: "Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl"
  periodicidade: "retrato diário; a fonte só publica a posição vigente (hoje com cerca de dois dias de atraso)"
  cobertura: {inicio: 2026-12, fim: em-curso}
  unidade: "uma agência (ou dependência) na posição do dia"
  granularidade: {espacial: município, temporal: dia (retrato)}
  formato_bruto: "JSON da API OData Olinda (Informes_Agencias v1, conjunto de entidades Agencias), um arquivo só por versão"
  lake: {estado: convertido, particoes: [], chave: [cnpj_basico, cnpj_sequencial, cnpj_digito_verificador, codigo_compe, codigo_municipio_ibge, data_posicao], colunas: 19}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-12-25
  versao_fetcher: 0.9.3
---

# Agências bancárias: retrato diário

## Resumo

Cadastro das agências e dependências das instituições financeiras, com CNPJ, endereço, município IBGE, CEP e data de início, na posição do último dia publicado.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `bcb-microdados/agencias` |
| Órgão | Banco Central do Brasil (BCB) |
| Página oficial | https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/$metadata |
| Licença | Não declarada para este conjunto. Os conjuntos do BCB no portal de dados abertos (dadosabertos.bcb.gov.br) usam a Open Data Commons Open Database License (ODbL): http://www.opendefinition.org/licenses/odc-odbl |
| Periodicidade | retrato diário; a fonte só publica a posição vigente (hoje com cerca de dois dias de atraso) |
| Cobertura | 2026-12 a em-curso |
| Unidade (uma linha) | uma agência (ou dependência) na posição do dia |
| Granularidade | espacial: município; temporal: dia (retrato) |
| Formato bruto | JSON da API OData Olinda (Informes_Agencias v1, conjunto de entidades Agencias), um arquivo só por versão |
| Estado no lake | convertido |
| Partições | — |
| Chave | `cnpj_basico`, `cnpj_sequencial`, `cnpj_digito_verificador`, `codigo_compe`, `codigo_municipio_ibge`, `data_posicao` |
| Colunas | 19 |
| Unidades de medida | — |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-12-25 |
| Versão do fetcher | 0.9.3 |

## Origem e coleta

- O fetcher consulta o conjunto de entidades `Agencias` do serviço Olinda `Informes_Agencias` v1 numa única requisição (`$top=100000`; 13.409 linhas, 5,9 MB em 2026-12-25). O serviço só publica a posição vigente: `$filter` por `Posicao` de outra data volta vazio, e não há histórico.
- A API não responde a `HEAD` e não manda `ETag` nem `Last-Modified`. O retrato é uma **dimensão**, como as do Focus e das taxas de juros: é consultado a cada execução (no máximo uma vez por dia) e só grava versão nova do bruto quando o conteúdo muda. As versões antigas ficam no bruto (`agencias/agencias@<AAAAMMDD>.json`, com o dia da coleta que mudou o conteúdo), então o histórico dos retratos está no bruto; o lake converte só a versão mais recente.
- Uma resposta com menos de 80% das linhas do retrato anterior é recusada (`o arquivo foi mantido`).

## Conteúdo

- Cobertura real em 2026-12-25: 13.409 linhas (agências e dependências), na posição de 2026-12-23.
- Uma linha por agência ou dependência, identificada pelo CNPJ completo (`cnpj_basico`, `cnpj_sequencial`, `cnpj_digito_verificador`); não há repetição de CNPJ no retrato conferido.
- Todas as linhas trazem a mesma `data_posicao`. A fonte publica o retrato com cerca de dois dias de atraso (2026-12-23 em 2026-12-25).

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

- Dataset `bcb-microdados/agencias`, **sem partição** (dimensão): um Parquet só, regravado quando chega uma versão nova do bruto. O lake guarda só o retrato mais recente; o histórico de retratos fica nas versões do bruto. Particionar por `data_posicao` e acumular os retratos no lake é uma decisão em aberto (ver o CHANGELOG).
- O Parquet é tipado pelo contrato de colunas `contratos/agencias.columns.toml` (versão 1): nomes, tipos, sentinelas, descrição e unidade de cada coluna estão nele e na tabela acima. Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, faz a conversão do arquivo falhar.
- Dataset novo no lake: não há nome nem tipo anterior a migrar.

## Cuidados de uso

- **É o retrato de um dia, não uma série.** Para saber quando uma agência abriu use `data_inicio_atividade`; o fechamento aparece como a ausência da linha num retrato posterior (compare versões do bruto).
- **O critério de inclusão não é documentado** pela fonte (agências, postos e dependências). Confira a contagem contra a ESTBAN por agência (`estban-agencia`) antes de tratá-la como universo.
- **O CNPJ vem em três colunas**: concatene `cnpj_basico`, `cnpj_sequencial` e `cnpj_digito_verificador` para o CNPJ de 14 dígitos (o `cnpj_agencia` da ESTBAN). O CEP mantém a máscara da fonte.
- **Nulos reais.** `numero_endereco` e `complemento_endereco` são vazios em boa parte das linhas; `codigo_compe` é nulo em quem não tem código de compensação (sociedades, por exemplo).

## Exemplos

```python
import polars as pl

ag = pl.read_parquet("lake/bcb-microdados/agencias/*.parquet")
mun = pl.read_parquet("lake/ibge-referencia/municipios/*.parquet")
# agências por município, com o nome oficial do município no IBGE
por_municipio = (
    ag.group_by("codigo_municipio_ibge")
    .agg(pl.len().alias("agencias"))
    .join(
        mun.select("codigo_municipio_ibge", "nome_municipio"),
        on="codigo_municipio_ibge",
        how="left",
    )
    .sort("agencias", descending=True)
)
```

## Referências

- Especificação do serviço Olinda `Informes_Agencias` v1 (`$metadata`): https://olinda.bcb.gov.br/olinda/servico/Informes_Agencias/versao/v1/odata/$metadata
