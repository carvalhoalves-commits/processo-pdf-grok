
"""Extração do texto de cada página do PDF.

Usa ``pypdf``. Se a página vier quase vazia e o ``pdftotext`` (poppler)
estiver instalado, tenta essa ferramenta. Com OCR habilitado (padrão
``auto``, quando o Tesseract com idioma ``por`` está disponível), as
páginas ainda vazias ou ilegíveis passam pelo Tesseract.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Literal

from pypdf import PdfReader

from .identificadores import (
    LIMIAR_EM_BRANCO,
    LIMIAR_ILEGIVEL,
    caracteres_uteis,
    extrair_identificadores,
    fundir_identificadores,
    remover_rodape,
)
from .modelos import Pagina
from .ocr import ocr_disponivel, ocr_pagina

ModoOCR = Literal["auto", "sempre", "nunca"]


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


def _montar_pagina(
    numero: int,
    texto: str,
    origem: str,
    *,
    ids_extra=None,
) -> Pagina:
    ids = extrair_identificadores(texto)
    if ids_extra is not None:
        ids = fundir_identificadores(ids, ids_extra)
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
        rotulo_pje=ids.rotulo_pje,
        caracteres_uteis=n,
        origem=origem,
        em_branco=em_branco,
        ilegivel=ilegivel,
    )


def _precisa_ocr(n_uteis: int, modo: ModoOCR, disponivel: bool) -> bool:
    if modo == "nunca" or not disponivel:
        return False
    if modo == "sempre":
        return True
    return n_uteis < LIMIAR_ILEGIVEL


def extrair_paginas(
    caminho: str | Path,
    *,
    ocr: ModoOCR = "auto",
) -> list[Pagina]:
    """Lê o PDF e devolve uma lista de páginas com texto e IDs.

    ``ocr``: ``auto`` (padrão) aplica OCR só em páginas com pouco texto,
    se o Tesseract estiver disponível; ``sempre`` tenta em todas;
    ``nunca`` desliga o OCR.
    """
    caminho = Path(caminho)
    if not caminho.is_file():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {caminho}")
    if ocr not in {"auto", "sempre", "nunca"}:
        raise ValueError(f"Modo de OCR inválido: {ocr}")
    disponivel = ocr_disponivel() if ocr != "nunca" else False
    leitor = PdfReader(str(caminho))
    paginas: list[Pagina] = []
    for indice, pagina_pdf in enumerate(leitor.pages, start=1):
        texto = pagina_pdf.extract_text() or ""
        origem = "pypdf"
        ids_base = extrair_identificadores(texto)
        n_provisorio = caracteres_uteis(remover_rodape(texto))
        if n_provisorio < LIMIAR_ILEGIVEL:
            alternativo = _pdftotext_pagina(caminho, indice)
            if alternativo is not None and caracteres_uteis(
                remover_rodape(alternativo)
            ) > n_provisorio:
                texto = alternativo
                origem = "pdftotext"
                n_provisorio = caracteres_uteis(remover_rodape(texto))
                ids_base = fundir_identificadores(
                    extrair_identificadores(texto), ids_base
                )
        if _precisa_ocr(n_provisorio, ocr, disponivel):
            obtido = ocr_pagina(caminho, indice)
            if obtido is not None:
                n_ocr = caracteres_uteis(remover_rodape(obtido))
                if n_ocr > n_provisorio:
                    texto = obtido
                    origem = "ocr"
                    ids_base = fundir_identificadores(
                        extrair_identificadores(obtido), ids_base
                    )
        paginas.append(_montar_pagina(indice, texto, origem, ids_extra=ids_base))
    return paginas
