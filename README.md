# bcb-microdados-fetcher

[![CI](https://github.com/Quantilica/bcb-microdados-fetcher/actions/workflows/test.yml/badge.svg)](https://github.com/Quantilica/bcb-microdados-fetcher/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Coletor e conversor Lake Hive para dados abertos de **Banco Central do Brasil — Microdados (SCR, ESTBAN, COSIF, Pix, expectativas do Focus, taxas de juros, agências, meios de pagamento e crédito rural do SICOR)** (`bcb-microdados`), parte do ecossistema [Quantilica](https://quantilica.com).

## Instalação

### Via CLI Quantilica (recomendado)

```bash
quantilica install bcb-microdados
```

Para instalar com suporte à conversão Parquet Lake:

```bash
quantilica install bcb-microdados --extra analysis
```

### Como biblioteca Python

```bash
uv add bcb-microdados-fetcher --index https://index.quantilica.com/simple/
```

Com o extra de análise analítica:

```bash
uv add 'bcb-microdados-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

## Uso via CLI

```bash
# Listar conjuntos disponíveis
quantilica bcb-microdados list

# Verificar novos arquivos e frescor
quantilica bcb-microdados check

# Sincronizar arquivos para o diretório local bruto
quantilica bcb-microdados sync -o /data/bcb-microdados

# Só o Focus e as taxas de juros (sync incremental: rebaixa os últimos 14 dias).
# `expectativas` (ou `focus`) e `juros` (ou `taxas-juros`) são apelidos que reúnem
# os conjuntos `expectativas-*` e `juros-*`; cada conjunto também é um grupo.
quantilica bcb-microdados sync expectativas juros -o /data/bcb-microdados
quantilica bcb-microdados sync expectativas-selic juros-mensal -o /data/bcb-microdados

# Agências (um retrato por data da posição, acumulado: a fonte não guarda histórico, então
# um dia sem coleta fica sem retrato), meios de pagamento (12 conjuntos, apelido `pagamentos`) e
# crédito rural por município (3 conjuntos, apelido `sicor`). O SICOR tem um
# arquivo por ano e conjunto desde 2013 (2025: 118, 190 e 204 MB de JSON; uns 6 a 7 GB
# no total) e a fonte leva de 5 a 15 s por mês pedido: a primeira coleta é longa.
quantilica bcb-microdados sync agencias pagamentos sicor -o /data/bcb-microdados

# Converter acervo bruto para o Universal Hive Parquet Lake
quantilica bcb-microdados convert -i /data/bcb-microdados --lake /data/lake
```

## Contrato de colunas

Cada dataset tem um contrato de colunas, o arquivo `contratos/<dataset>.columns.toml` empacotado com o fetcher (39 contratos, um por dataset). Ele é a fonte única de nomes e tipos do Parquet: diz o nome da coluna no lake, o nome dela na fonte (por era, quando o cabeçalho mudou), o tipo, o formato das datas, as sentinelas que viram nulo, a descrição e a unidade que alimentam a documentação. O conversor o lê por `bcb_microdados_fetcher.lake.contrato("<dataset>")` e o rodapé de cada Parquet registra `quantilica.schema_version`, a versão e o SHA-256 do contrato.

- Valores em reais são `decimal(p,s)` (somas exatas), as contagens são inteiros, as estatísticas do Focus e as taxas de juros são `float64`, as datas são `date` e os códigos (UF, município, CNPJ, conta, documento) são sempre texto, com os zeros à esquerda.
- O sigilo estatístico do SCR (`-1` no número de operações) é a sentinela `-1`: a coluna fica nula e `em_sigilo` guarda a marca.
- Uma coluna da fonte que o contrato não declara, ou um valor que não converte para o tipo, **faz a conversão do arquivo falhar**, com a coluna e exemplos na mensagem.
- Mudar o contrato (versão ou conteúdo) faz o próximo `convert` reconverter os arquivos, sem `--force`.
- No COSIF, os leiautes de cabeçalho da fonte (com e sem `ATRIBUTO`, `AGENCIA`, `REALIZAVEL ATE 3M`) cabem no mesmo contrato: cada segmento e mês é um Parquet só, e a coluna que um leiaute não traz fica nula.

## Documentação dos dados

O que cada dataset contém, de onde vem, como chega ao lake e os cuidados de uso: [docs/README.md](docs/README.md).

## Licença

Distribuído sob licença MIT. Consulte [LICENSE](LICENSE) para mais detalhes.
