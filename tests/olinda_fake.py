"""Servidor OData falso do Olinda, em cima do transporte simulado do cliente HTTP.

Imita o que a fonte faz de verdade (sondado em 12/2026) e o que ela recusa:

- ``$filter`` por ``chave ge|gt|le|lt|eq 'valor'`` ligados por ``and``;
- ``$orderby`` por várias colunas separadas por vírgula, **sem espaço**: com ``, `` a
  fonte responde 400 ``The URI is malformed``;
- espaço como ``%20``: com ``+`` a fonte responde 400 (``Edm.Boolean`` e ``Edm.String``
  incompatíveis);
- ``$top``, e nada de ``$skip`` profundo (``$skip`` aqui só é contado, para os testes
  provarem que o sync nunca o usa);
- sem ``ETag`` nem ``Last-Modified``; ``HEAD`` responde 403;
- funções do serviço de meios de pagamento (``Nome(param=@param)?@param='AAAAT'``): o
  parâmetro é o piso do período (devolve do piso em diante) e
  ``$filter``, ``$orderby`` e ``$skip`` dão 500, como na fonte;
- ``$top`` acima do máximo da fonte (100 mil) dá 500, se o teste liga ``top_maximo``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote

import httpx2

HTML_429 = b"<html><body><h1>429 Too Many Requests</h1></body></html>"
HTML_BLOQUEIO = (
    b"<html><head><title>Request Rejected</title></head><body>The requested URL was "
    b"rejected. Please consult with your administrator.</body></html>"
)
_COND = re.compile(r"(\w+) (ge|gt|le|lt|eq) '([^']*)'")
_OPS: dict[str, Callable[[Any, Any], bool]] = {
    "ge": lambda a, b: a >= b,
    "gt": lambda a, b: a > b,
    "le": lambda a, b: a <= b,
    "lt": lambda a, b: a < b,
    "eq": lambda a, b: a == b,
}


def _erro(status: int, mensagem: str) -> httpx2.Response:
    corpo = f'/*{{\n  "codigo" : {status},\n  "mensagem" : "{mensagem}"\n}}*/'
    return httpx2.Response(
        status, content=corpo.encode(), headers={"Content-Type": "application/json"}
    )


@dataclass(frozen=True)
class Funcao:
    """Uma função OData com piso de período: ``chave`` é a coluna do período e
    ``piso`` converte o valor dela no texto comparável com o parâmetro."""

    chave: str
    piso: Callable[[Any], str] = str


class FakeOlinda:
    """Serve conjuntos de entidades em memória: ``conjuntos[nome] = linhas``.

    ``funcoes[nome]`` marca o conjunto como função com piso de período (``Funcao``).
    """

    def __init__(
        self,
        conjuntos: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
        *,
        host: str = "olinda.bcb.gov.br",
        servicos: Mapping[str, str] | None = None,
        funcoes: Mapping[str, Funcao] | None = None,
    ) -> None:
        self.funcoes = dict(funcoes or {})
        #: ``$top`` acima disto dá 500 (a fonte do SICOR recusa mais de 100 mil).
        self.top_maximo: int | None = None
        #: conjunto -> serviço (``Expectativas``, ``taxaJuros``), para o documento do
        #: serviço listar só os seus; sem isso todo documento lista todos.
        self.servicos = dict(servicos or {})
        self.conjuntos = {k: [dict(r) for r in v] for k, v in (conjuntos or {}).items()}
        self.host = host
        #: URLs pedidas, na ordem (só ``GET``).
        self.urls: list[str] = []
        #: ``$filter`` de cada pedido de dados.
        self.filtros: list[str] = []
        self.skips = 0
        #: pedidos de dados que ainda vão receber 429 em HTML.
        self.recusar_429 = 0
        #: a partir deste número de pedido de dados (1 é o primeiro), erro 500.
        self.cair_no_pedido: int | None = None
        self.cabecalhos_429: dict[str, str] = {}
        #: os próximos pedidos de dados recebem a página de bloqueio do WAF com 200.
        self.bloquear_200 = 0
        self._pedidos_de_dados = 0

    # transporte --------------------------------------------------------------------
    def transporte(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self._responder)

    def _responder(self, request: httpx2.Request) -> httpx2.Response:
        if request.method != "GET":
            return _erro(403, "Forbidden")
        url = str(request.url)
        self.urls.append(url)
        bruto = request.url.query.decode()
        if "+" in bruto:
            return _erro(
                400, "The types 'Edm.Boolean' and 'Edm.String' are not compatible."
            )
        opcoes = {}
        for par in filter(None, bruto.split("&")):
            nome, _, valor = par.partition("=")
            opcoes[unquote(nome)] = unquote(valor)
        if ", " in opcoes.get("$orderby", "") or ", " in opcoes.get("$select", ""):
            return _erro(400, "The URI is malformed.")
        conjunto = request.url.path.rstrip("/").rsplit("/", 1)[-1]
        funcao, _, parametro = conjunto.partition("(")
        parametro = parametro.partition("=")[0]
        if parametro:
            conjunto = funcao
        if conjunto == "odata":  # documento do serviço
            servico = request.url.path.split("/servico/")[-1].split("/")[0]
            nomes = [
                {"name": n, "url": n}
                for n in self.conjuntos
                if not self.servicos or self.servicos.get(n) == servico
            ]
            return httpx2.Response(200, json={"value": nomes})
        if conjunto not in self.conjuntos:
            return _erro(404, "Not Found")
        self._pedidos_de_dados += 1
        if "$skip" in opcoes:
            self.skips += 1
        if self.recusar_429 > 0:
            self.recusar_429 -= 1
            return httpx2.Response(
                429,
                content=HTML_429,
                headers={"Content-Type": "text/html", **self.cabecalhos_429},
            )
        if self.bloquear_200 > 0:
            self.bloquear_200 -= 1
            return httpx2.Response(
                200,
                content=HTML_BLOQUEIO,
                headers={"Content-Type": "text/html; charset=utf-8"},
            )
        if self.cair_no_pedido and self._pedidos_de_dados >= self.cair_no_pedido:
            return _erro(500, "Internal Server Error")
        if self.top_maximo and int(opcoes.get("$top", "0")) > self.top_maximo:
            return _erro(500, "Erro desconhecido")
        if conjunto in self.funcoes:
            if {"$filter", "$orderby", "$skip"} & set(opcoes):
                return _erro(500, "Erro desconhecido")
            linhas = self._consultar_funcao(
                self.funcoes[conjunto], self.conjuntos[conjunto], parametro, opcoes
            )
            self.filtros.append(opcoes.get(f"@{parametro}", ""))
            return httpx2.Response(
                200,
                content=json.dumps({"value": linhas}, ensure_ascii=False).encode(),
                headers={"Content-Type": "application/json;odata.metadata=minimal"},
            )
        self.filtros.append(opcoes.get("$filter", ""))
        linhas = self._consultar(self.conjuntos[conjunto], opcoes)
        return httpx2.Response(
            200,
            content=json.dumps({"value": linhas}, ensure_ascii=False).encode(),
            headers={"Content-Type": "application/json;odata.metadata=minimal"},
        )

    @staticmethod
    def _consultar(
        linhas: list[dict[str, Any]], opcoes: Mapping[str, str]
    ) -> list[dict[str, Any]]:
        saida = list(linhas)
        for coluna, op, valor in _COND.findall(opcoes.get("$filter", "")):
            saida = [
                r
                for r in saida
                if r.get(coluna) is not None and _OPS[op](str(r[coluna]), valor)
            ]
        ordem = [c for c in opcoes.get("$orderby", "").split(",") if c]
        if ordem:
            saida.sort(
                key=lambda r: tuple((r.get(c) is None, str(r.get(c))) for c in ordem)
            )
        if "$top" in opcoes:
            saida = saida[: int(opcoes["$top"])]
        return saida

    @staticmethod
    def _consultar_funcao(
        funcao: Funcao,
        linhas: list[dict[str, Any]],
        parametro: str,
        opcoes: Mapping[str, str],
    ) -> list[dict[str, Any]]:
        piso = opcoes.get(f"@{parametro}", "").strip("'")
        saida = [r for r in linhas if funcao.piso(r[funcao.chave]) >= piso]
        saida.sort(key=lambda r: funcao.piso(r[funcao.chave]))
        if "$top" in opcoes:
            saida = saida[: int(opcoes["$top"])]
        return saida

    # utilidades --------------------------------------------------------------------
    def pedidos_de_dados(self) -> int:
        return len(self.filtros)


class Relogio:
    """Relógio e sono falsos: o teste enxerga as pausas sem esperar por elas."""

    def __init__(self) -> None:
        self.agora = 1000.0
        self.pausas: list[float] = []

    def clock(self) -> float:
        return self.agora

    def sleep(self, segundos: float) -> None:
        self.pausas.append(segundos)
        self.agora += segundos


def cliente(fake: FakeOlinda, relogio: Relogio | None = None, *, attempts: int = 3):
    """``HttpClient`` do transporte simulado, com a política do Olinda do fetcher."""
    from quantilica.core.http import HttpClient

    from bcb_microdados_fetcher.client import olinda_host_policy

    relogio = relogio or Relogio()
    politica = olinda_host_policy()
    client = HttpClient(
        timeout=10,
        attempts=attempts,
        retry_base_delay=0.01,
        emulate_browser=True,
        transport=fake.transporte(),
        host_policies={fake.host: politica},
    )
    client._clock = relogio.clock
    client._sleep = relogio.sleep
    return client
