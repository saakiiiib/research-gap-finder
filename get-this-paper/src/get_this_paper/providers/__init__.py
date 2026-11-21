"""Legal scholarly access provider registry."""

from __future__ import annotations

from .arxiv import resolve_arxiv
from .core import resolve_core
from .crossref import resolve_crossref
from .doaj import resolve_doaj
from .europepmc import resolve_europepmc
from .open_access_button import resolve_open_access_button
from .openaire import resolve_openaire
from .openalex import resolve_openalex
from .semantic_scholar import resolve_semantic_scholar
from .unpaywall import resolve_unpaywall

DEFAULT_PROVIDERS: list[str] = [
    "crossref",
    "unpaywall",
    "openalex",
    "europepmc",
    "semantic_scholar",
    "arxiv",
    "core",
    "openaire",
    "doaj",
    "open_access_button",
]

ALL_PROVIDERS: set[str] = set(DEFAULT_PROVIDERS)

__all__ = [
    "ALL_PROVIDERS",
    "DEFAULT_PROVIDERS",
    "resolve_arxiv",
    "resolve_core",
    "resolve_crossref",
    "resolve_doaj",
    "resolve_europepmc",
    "resolve_open_access_button",
    "resolve_openaire",
    "resolve_openalex",
    "resolve_semantic_scholar",
    "resolve_unpaywall",
]
