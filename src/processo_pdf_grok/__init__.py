"""Análise de processo integral em PDF, com conferência de folhas e IDs do PJe."""

from .modelos import Peca, Pagina, Relatorio, AchadoVerificacao
from .extracao import extrair_paginas
from .ocr import ocr_disponivel
from .verificacao import verificar_paginas
from .indice import montar_indice
from .relatorio import analisar, formatar_texto, formatar_json

__version__ = "0.2.0"
__all__ = [
    "Peca",
    "Pagina",
    "Relatorio",
    "AchadoVerificacao",
    "extrair_paginas",
    "ocr_disponivel",
    "verificar_paginas",
    "montar_indice",
    "analisar",
    "formatar_texto",
    "formatar_json",
    "__version__",
]
