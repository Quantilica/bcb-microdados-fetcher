"""HTTP and discovery client for Banco Central do Brasil microdata."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import quote

from quantilica.core.http import (
    HostPolicy,
    HttpClient,
    HttpStatusError,
    resolve_verify_from_env,
)
from quantilica.core.logging import get_logger
from quantilica.core.odata import ODataPaginationError, PageFetcher

from .constants import (
    BCB_CONTEUDO_URL,
    BCB_DOCUMENTOS_URL,
    OLINDA_HOST,
)

logger = get_logger(__name__)

OLINDA_INTERVALO = 1.0
"""Segundos entre requisições ao Olinda (a latência já é de 1 a 20 s por consulta)."""
OLINDA_PAUSA_429 = 30.0
"""Pausa inicial do host depois de um 429 sem ``Retry-After`` (dobra a cada 429)."""
OLINDA_PAUSA_MAXIMA = 300.0


def olinda_host_policy() -> HostPolicy:
    """Política do host do Olinda: um pedido por segundo, no máximo dois ao mesmo
    tempo, e pausa do host inteiro (não só da requisição recusada) num 429.

    Sem disjuntor: o ``breaker_threshold`` ainda não foi revisado depois da
    reescrita do core.
    """
    return HostPolicy(
        min_interval=OLINDA_INTERVALO,
        max_concurrency=2,
        burst=1,
        backoff_base=OLINDA_PAUSA_429,
        backoff_max=OLINDA_PAUSA_MAXIMA,
    )


def with_host_policies(client: HttpClient) -> HttpClient:
    """Põe no ``client`` a política dos hosts do BCB sem tirar a que já houver."""
    client.host_policies = {OLINDA_HOST: olinda_host_policy(), **client.host_policies}
    return client


def _default_http_client() -> HttpClient:
    """Cliente padrão do host (``QUANTILICA_HTTP_*``, SSL, CA), com plano B do core."""
    try:
        from quantilica.cli.sdk import default_client
    except ImportError:  # CLI autônoma, sem o host instalado
        return with_host_policies(
            HttpClient(verify=resolve_verify_from_env(), emulate_browser=True)
        )
    return with_host_policies(default_client())


def bcb_client() -> HttpClient:
    """O cliente padrão do host com a política dos hosts do BCB (ritmo e 429)."""
    return _default_http_client()


def olinda_url(url: str, params: Mapping[str, str]) -> str:
    """``url`` com as opções de consulta OData em percent-encoding.

    O Olinda recusa duas coisas que o ``params=`` do cliente HTTP e o
    ``iter_odata_key_pages`` produzem: o ``+`` no lugar do espaço (400 ``Edm.Boolean``
    e ``Edm.String`` incompatíveis) e o espaço depois da vírgula em ``$orderby`` e
    ``$select`` (400 ``The URI is malformed``). Aqui o espaço sai ``%20``, ``'``, ``$``
    e ``,`` ficam como estão e a vírgula perde o espaço que a segue nessas duas
    opções.
    """
    pairs = []
    for key, value in params.items():
        text = str(value)
        if key in ("$orderby", "$select"):
            text = re.sub(r",\s+", ",", text)
        pairs.append(f"{key}={quote(text, safe=chr(39) + '$,()')}")
    query = "&".join(pairs)
    return f"{url}?{query}" if query else url


def olinda_page_fetcher(client: HttpClient, url: str) -> PageFetcher:
    """``fetch_page`` do ``quantilica.core.odata`` para um conjunto de entidades.

    Faz o GET com a consulta montada por :func:`olinda_url` (o ``http_odata_fetcher``
    do core passa ``params=``, que o Olinda recusa) e devolve ``value``. Uma
    resposta 200 sem lista em ``value`` é erro, não página vazia: truncaria a carga.
    """

    def fetch(params: Mapping[str, str]) -> Sequence[Mapping[str, Any]]:
        payload = client.get_json(olinda_url(url, {"$format": "json", **params}))
        rows = payload.get("value") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            raise ODataPaginationError(
                f"resposta de {url} sem lista em 'value' "
                f"({type(payload).__name__}); recusada como página vazia"
            )
        return rows

    return fetch


class BcbMicrodadosClient:
    """Client for discovering BCB microdata files (o download é do ``sync`` do host)."""

    def __init__(
        self,
        *,
        client: HttpClient | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.client = client or _default_http_client()
        self.logger = logger or get_logger(__name__)

    def get_conteudo_site(self, identificador: str) -> dict[str, Any]:
        """Fetch list metadata (tronco and guidLista) for an identifier."""
        params = {"identificador": identificador}
        data = self.client.get_json(BCB_CONTEUDO_URL, params=params)
        if isinstance(data, dict):
            # Might be {"conteudo": [{"tronco": ..., "guidLista": ...}]} or direct
            items = data.get("conteudo")
            if isinstance(items, list) and items:
                return items[0]
            return data
        return {}

    def list_documentos(
        self,
        *,
        tronco: str,
        guid_lista: str,
        pasta: str,
        qtd_itens: int = 9999,
    ) -> list[dict[str, Any]]:
        """List documents inside a pasta using Documentos/byListGuid.

        Levanta a exceção do cliente HTTP se a listagem falhar (quem chama decide
        entre contar o erro e seguir), e ``ValueError`` se a resposta não tiver o
        formato ``{"conteudo": [...]}``.
        """
        params = {
            "tronco": tronco,
            "guidLista": guid_lista,
            "pasta": pasta,
            "ordem": "DataDocumento desc",
            "qtditens": qtd_itens,
        }
        data = self.client.get_json(BCB_DOCUMENTOS_URL, params=params)
        items = data.get("conteudo") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ValueError(f"Resposta inesperada da listagem de {pasta!r}")
        return items

    def list_entity_sets(self, service_url: str) -> set[str]:
        """Nomes dos conjuntos de entidades do documento de um serviço OData.

        Levanta a exceção do cliente se a consulta falhar, e ``ValueError`` se a
        resposta não for o documento (``{"value": [{"name": ...}]}``).
        """
        data = self.client.get_json(olinda_url(service_url + "/", {"$format": "json"}))
        items = data.get("value") if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ValueError(f"Documento do serviço {service_url} fora do formato")
        return {str(i["name"]) for i in items if isinstance(i, dict) and "name" in i}

    def url_exists(self, url: str) -> bool | None:
        """HEAD (ou GET só de cabeçalhos): ``True``/``False``, ``None`` se incerto.

        ``False`` só para 404 real; qualquer outra falha devolve ``None`` para que o
        chamador não trate indisponibilidade transitória como arquivo inexistente.
        """
        try:
            self.client.head_or_get(url)
            return True
        except HttpStatusError as exc:
            return False if exc.status_code == 404 else None
        except Exception as exc:
            self.logger.warning("HEAD %s falhou: %s", url, exc)
            return None

    def has_rows(self, url: str) -> bool | None:
        """Consulta OData com ``$top=1``: ``True`` se vier ao menos uma linha.

        ``False`` só para resposta válida com ``value`` vazio (mês ainda não
        publicado); falha de rede/HTTP devolve ``None`` (inconclusivo).
        """
        probe = re.sub(r"\$top=\d+", "$top=1", url)
        try:
            data = self.client.get_json(probe)
        except Exception as exc:
            self.logger.warning("consulta OData %s falhou: %s", probe, exc)
            return None
        value = data.get("value") if isinstance(data, dict) else None
        if not isinstance(value, list):
            return None
        return bool(value)
