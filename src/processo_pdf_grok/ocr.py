
"""OCR opcional de páginas com pouco ou nenhum texto.

Usa o CLI do Tesseract (idioma ``por``) sobre uma imagem gerada pelo
``pdftoppm``. Se as ferramentas não estiverem instaladas, a extração
segue só com ``pypdf``/``pdftotext``.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

IDIOMA_PADRAO = "por"


def ocr_disponivel(idioma: str = IDIOMA_PADRAO) -> bool:
    """Indica se o Tesseract, o idioma e o pdftoppm estão à disposição."""
    if not shutil.which("tesseract") or not shutil.which("pdftoppm"):
        return False
    try:
        concluido = subprocess.run(
            ["tesseract", "--list-langs"],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    listagem = (concluido.stdout or "") + "\n" + (concluido.stderr or "")
    return idioma in {linha.strip() for linha in listagem.splitlines()}


def ocr_pagina(
    caminho: str | Path,
    numero: int,
    *,
    idioma: str = IDIOMA_PADRAO,
    dpi: int = 200,
    timeout: float = 60,
) -> str | None:
    """Devolve o texto OCR da página, ou None se falhar."""
    if not ocr_disponivel(idioma):
        return None
    caminho = Path(caminho)
    try:
        with tempfile.TemporaryDirectory(prefix="processo-pdf-ocr-") as tmp:
            prefixo = Path(tmp) / "pag"
            render = subprocess.run(
                [
                    "pdftoppm",
                    "-f",
                    str(numero),
                    "-l",
                    str(numero),
                    "-png",
                    "-r",
                    str(dpi),
                    str(caminho),
                    str(prefixo),
                ],
                check=False,
                capture_output=True,
                timeout=timeout,
            )
            if render.returncode != 0:
                return None
            imagens = sorted(Path(tmp).glob("*.png"))
            if not imagens:
                return None
            leitura = subprocess.run(
                ["tesseract", str(imagens[0]), "stdout", "-l", idioma, "--psm", "3"],
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            if leitura.returncode != 0:
                return None
            return leitura.stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return None
