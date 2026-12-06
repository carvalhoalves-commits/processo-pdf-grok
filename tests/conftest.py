
from __future__ import annotations

from pathlib import Path

import pytest

from processo_pdf_grok.amostra import gerar_amostra
from processo_pdf_grok.extracao import extrair_paginas


@pytest.fixture(scope="session")
def amostra_pdf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    destino = tmp_path_factory.mktemp("pdf") / "processo-ficticio.pdf"
    return gerar_amostra(destino)


@pytest.fixture(scope="session")
def paginas_amostra(amostra_pdf: Path):
    return extrair_paginas(amostra_pdf)
