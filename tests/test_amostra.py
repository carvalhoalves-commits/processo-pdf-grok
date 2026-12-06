
from pypdf import PdfReader


def test_amostra_tem_18_paginas_e_e_ficticia(amostra_pdf):
    leitor = PdfReader(str(amostra_pdf))
    assert len(leitor.pages) == 18
    texto0 = leitor.pages[0].extract_text() or ""
    assert "FICTÍCIO" in texto0.upper() or "fictício" in texto0.lower()
    assert "0000000-00.2024.8.05.0000" in texto0
