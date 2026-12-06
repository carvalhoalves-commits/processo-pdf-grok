"""Análise de processo integral em PDF, com conferência de folhas e IDs do PJe."""

from .modelos import Peca, Pagina, Relatorio, AchadoVerificacao
from .extracao import extrair_paginas
from .verificacao import verificar_paginas
from .indice import montar_indice
from .relatorio import analisar, formatar_texto, formatar_json

__version__ = "0.1.0"
__all__ = [
    "Peca",
    "Pagina",
    "Relatorio",
    "AchadoVerificacao",
    "extrair_paginas",
    "verificar_paginas",
    "montar_indice",
    "analisar",
    "formatar_texto",
    "formatar_json",
    "__version__",
]
