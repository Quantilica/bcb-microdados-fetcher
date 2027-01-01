"""Testes-padrão do molde de fetcher (identidade, CLI autônoma, convert, docs)."""

from quantilica.core.testing import FetcherKitTests


class TestKit(FetcherKitTests):
    package = "bcb_microdados_fetcher"
    source_id = "bcb-microdados"
    docs_strict = True
