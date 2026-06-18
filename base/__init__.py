"""Base: logica pura da simulacao. Sem I/O, sem print, sem threads/sockets."""

from .grade import (
    IGNORANTE,
    ESPALHADOR,
    INATIVO,
    criar_grade,
    contar_estados,
)
from .regra import (
    contar_vizinhos_espalhadores,
    proxima_geracao,
)

__all__ = [
    "IGNORANTE",
    "ESPALHADOR",
    "INATIVO",
    "criar_grade",
    "contar_estados",
    "contar_vizinhos_espalhadores",
    "proxima_geracao",
]