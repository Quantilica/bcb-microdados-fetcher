"""Regra de renomeação do bruto do BCB (ponto de entrada ``quantilica.renomeacoes``).

Os identificadores dos datasets passam a seguir a gramática em kebab, e cada dataset
ganha a própria pasta no bruto, com o mesmo prefixo nos arquivos:

- ``estban/estban_agencia_AAAA-MM@<carimbo>.<ext>`` ->
  ``estban-agencia/estban-agencia_AAAA-MM@<carimbo>.<ext>``, e o mesmo para
  ``estban_municipio`` -> ``estban-municipio`` (a pasta ``estban`` guardava os dois
  datasets, que passam a ter pasta cada);
- ``pix_municipio_transacoes/pix_municipio_transacoes_AAAA-MM.json`` ->
  ``pix-municipio-transacoes/pix-municipio-transacoes_AAAA-MM.json``;
- ``scr_sub_regiao/scr_sub_regiao_AAAA-MM.json`` ->
  ``scr-sub-regiao/scr-sub-regiao_AAAA-MM.json``;
- ``scr/scrdata_AAAA@<carimbo>.<ext>`` -> ``scr/scr_AAAA@<carimbo>.<ext>`` (a pasta
  não muda; o prefixo do arquivo passa a ser o da pasta).

O carimbo ``@AAAAMMDD`` não se inventa: arquivo sem carimbo (Pix e SCR por
sub-região) continua sem, e o carimbo existente é mantido. A regra é idempotente: um
caminho que já está no nome novo não muda (``None``). Sob uma pasta legada, o nome fora
do padrão (ou numa profundidade diferente de ``<pasta>/<arquivo>``) é erro
(``ValueError``): renomear só a pasta deixaria o arquivo fora da convenção.

O sidecar ``<arquivo>.manifest.json`` segue o arquivo: a regra aceita o caminho dele e
devolve o do sidecar do nome novo.

A regra devolve só o caminho novo; o ``dataset_id`` é a pasta nova (segundo segmento),
que é o que o protocolo assume.
"""

from __future__ import annotations

import re

from .constants import PIX_DATASET, SCR_DATASET, SCR_SUBREGIAO_DATASET, SOURCE_ID

SIDECAR = ".manifest.json"

_ANO = r"(?:19|20)\d{2}"
_MES = r"(?:0[1-9]|1[0-2])"
_CARIMBO = r"(?P<carimbo>@\d{8}(?:T\d{6})?)?"

#: pasta legada -> padrão do nome legado (o grupo ``tipo``, quando existe, escolhe o
#: dataset; sem ele o dataset é o do próprio mapa de ``_DATASET``).
_LEGADO = {
    "estban": re.compile(
        rf"^estban_(?P<tipo>agencia|municipio)_(?P<token>{_ANO}-{_MES})"
        rf"{_CARIMBO}(?P<ext>\.(?:zip|csv))$"
    ),
    "pix_municipio_transacoes": re.compile(
        rf"^pix_municipio_transacoes_(?P<token>{_ANO}-{_MES})"
        rf"{_CARIMBO}(?P<ext>\.json)$"
    ),
    "scr_sub_regiao": re.compile(
        rf"^scr_sub_regiao_(?P<token>{_ANO}-{_MES}){_CARIMBO}(?P<ext>\.json)$"
    ),
    # a pasta ``scr`` não muda; só o prefixo do arquivo (``scrdata_`` -> ``scr_``)
    SCR_DATASET: re.compile(
        rf"^scrdata_(?P<token>{_ANO}){_CARIMBO}(?P<ext>\.(?:zip|csv))$"
    ),
}
_DATASET = {
    "pix_municipio_transacoes": PIX_DATASET,
    "scr_sub_regiao": SCR_SUBREGIAO_DATASET,
    SCR_DATASET: SCR_DATASET,
}
#: nome já na convenção na pasta ``scr`` (única que mantém o nome da pasta).
_SCR_NOVO = re.compile(rf"^scr_{_ANO}{_CARIMBO}\.(?:zip|csv)$")


def renomear(caminho: str) -> str | None:
    """Caminho novo do arquivo do bruto do BCB, ou ``None`` se não muda.

    Args:
        caminho: ``original_path`` relativo à raiz do bruto, por exemplo
            ``bcb-microdados/estban/estban_agencia_1988-07@20230810.zip``. O caminho
            do sidecar (``...zip.manifest.json``) vale também.

    Raises:
        ValueError: O arquivo está numa pasta legada, mas o nome não segue o
            padrão conhecido.
    """
    if caminho.endswith(SIDECAR):
        novo = renomear(caminho[: -len(SIDECAR)])
        return None if novo is None else novo + SIDECAR
    partes = caminho.split("/")
    if len(partes) < 3 or partes[0] != SOURCE_ID:
        return None
    pasta = partes[1]
    padrao = _LEGADO.get(pasta)
    if padrao is None:
        return None  # pasta que não muda, inclusive as que já estão na convenção
    # Tudo o que está sob uma pasta legada, em qualquer profundidade, ou casa com o
    # padrão (``<pasta>/<arquivo>``) ou é erro: renomear só a pasta deixaria o
    # arquivo fora da convenção.
    nome = partes[-1]
    if len(partes) == 3 and pasta == SCR_DATASET and _SCR_NOVO.match(nome):
        return None  # já na convenção
    achado = padrao.match(nome) if len(partes) == 3 else None
    if achado is None:
        raise ValueError(
            f"Caminho fora do padrão em {pasta}/: {'/'.join(partes[1:])!r}"
        )
    dataset = _DATASET.get(pasta) or f"estban-{achado['tipo']}"
    novo_nome = f"{dataset}_{achado['token']}{achado['carimbo'] or ''}{achado['ext']}"
    return f"{SOURCE_ID}/{dataset}/{novo_nome}"
