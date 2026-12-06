
"""Extração do texto de cada página do PDF.

Usa ``pypdf``. Se a página vier quase vazia e o ``pdftotext`` (poppler)
estiver instalado, tenta essa ferramenta como alternativa. Páginas com
pouco ou nenhum texto são marcadas como em branco ou ilegíveis (neste
caso, sugere-se OCR).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader

from .identificadores import (
    LIMIAR_EM_BRANCO,
    LIMIAR_ILEGIVEL,
    caracteres_uteis,
    extrair_identificadores,
    remover_rodape,
)
from .modelos import Pagina


def _pdftotext_pagina(caminho: Path, numero: int) -> str | None:
    binario = shutil.which("pdftotext")
    if not binario:
        return None
    try:
        concluido = subprocess.run(
            [
                binario,
                "-layout",
                "-f",
                str(numero),
                "-l",
                str(numero),
                str(caminho),
                "-",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if concluido.returncode != 0:
        return None
    return concluido.stdout or ""


def _classificar_texto(texto_util: str) -> tuple[int, bool, bool]:
    n = caracteres_uteis(texto_util)
    em_branco = n < LIMIAR_EM_BRANCO
    ilegivel = (not em_branco) and n < LIMIAR_ILEGIVEL
    return n, em_branco, ilegivel


def _montar_pagina(numero: int, texto: str, origem: str) -> Pagina:
    ids = extrair_identificadores(texto)
    util = remover_rodape(texto)
    n, em_branco, ilegivel = _classificar_texto(util)
    return Pagina(
        pagina_pdf=numero,
        texto=texto,
        texto_sem_rodape=util,
        id_documento=ids.id_documento,
        pagina_documento=ids.pagina_documento,
        folha=ids.folha,
        pagina_de=ids.pagina_de,
        assinado=ids.assinado,
        caracteres_uteis=n,
        origem=origem,
        em_branco=em_branco,
        ilegivel=ilegivel,
    )


def extrair_paginas(caminho: str | Path) -> list[Pagina]:
    """Lê o PDF e devolve uma lista de páginas com texto e IDs."""
    caminho = Path(caminho)
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {caminho}")
    leitor = PdfReader(str(caminho))
    paginas: list[Pagina] = []
    for indice, pagina_pdf in enumerate(leitor.pages, start=1):
        texto = pagina_pdf.extract_text() or ""
        origem = "pypdf"
        n_provisorio = caracteres_uteis(remover_rodape(texto))
        if n_provisorio < LIMIAR_ILEGIVEL:
            alternativo = _pdftotext_pagina(caminho, indice)
            if alternativo is not None and caracteres_uteis(
                remover_rodape(alternativo)
            ) > n_provisorio:
                texto = alternativo
                origem = "pdftotext"
        paginas.append(_montar_pagina(indice, texto, origem))
    return paginas
