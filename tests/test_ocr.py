
from __future__ import annotations

from pathlib import Path

import pytest

from processo_pdf_grok.extracao import extrair_paginas
from processo_pdf_grok.ocr import ocr_disponivel


def _pdf_somente_imagem(destino: Path, texto: str) -> Path:
    """Gera um PDF sem camada de texto, só com a imagem da página."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        origem = Path(tmp) / "texto.pdf"
        c = canvas.Canvas(str(origem), pagesize=A4)
        c.setFont("Times-Bold", 22)
        c.drawString(80, 700, "PETIÇÃO INICIAL FICTÍCIA")
        c.setFont("Times-Roman", 12)
        y = 660
        for linha in texto.splitlines():
            c.drawString(80, y, linha)
            y -= 18
        c.setFont("Times-Roman", 9)
        c.drawString(80, 40, "Num. 88001999 - Pág. 1")
        c.save()
        prefixo = Path(tmp) / "pag"
        render = subprocess.run(
            [
                "pdftoppm",
                "-png",
                "-r",
                "150",
                str(origem),
                str(prefixo),
            ],
            check=True,
            capture_output=True,
        )
        imagens = list(Path(tmp).glob("*.png"))
        assert imagens, render.stderr
        c2 = canvas.Canvas(str(destino), pagesize=A4)
        c2.drawImage(str(imagens[0]), 0, 0, width=A4[0], height=A4[1])
        c2.save()
    return destino


@pytest.mark.skipif(
    not ocr_disponivel(),
    reason="Tesseract (idioma por) ou pdftoppm ausente",
)
def test_ocr_le_pagina_sem_camada_de_texto(tmp_path: Path):
    pdf = _pdf_somente_imagem(
        tmp_path / "escaneado-ficticio.pdf",
        "Fulano de Tal propõe ação fictícia apenas para teste de OCR.",
    )
    sem_ocr = extrair_paginas(pdf, ocr="nunca")
    assert sem_ocr[0].em_branco or "PETIÇÃO" not in (sem_ocr[0].texto or "").upper()

    com_ocr = extrair_paginas(pdf, ocr="auto")
    pagina = com_ocr[0]
    assert pagina.origem == "ocr"
    conjunto = (pagina.texto + " " + pagina.texto_sem_rodape).upper()
    assert "PETIÇÃO" in conjunto or "PETICAO" in conjunto or "INICIAL" in conjunto
    # O rodapé pode vir do OCR ou, se falhar, não quebra o teste principal.
    if pagina.id_documento:
        assert pagina.id_documento == "88001999"
