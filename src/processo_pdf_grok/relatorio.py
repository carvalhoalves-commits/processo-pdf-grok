
"""Montagem do relatório em texto e em JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .client import HttpGrokClient
from .extracao import ModoOCR, extrair_paginas
from .indice import aplicar_indice_grok, montar_indice
from .modelos import Relatorio
from .resumo import resumo_mock, resumir_com_grok
from .verificacao import verificar_paginas

AVISO_PADRAO = "O advogado sempre confere o PDF original e este relatório."
AVISO_LGPD = (
    "Atenção à LGPD: um processo integral contém dados pessoais. Rode a "
    "análise em ambiente controlado e só envie trechos à API do Grok se "
    "houver base legal e minimização adequadas."
)


def analisar(
    caminho: str | Path,
    *,
    resumo: bool = False,
    mock: bool = False,
    cliente: Any | None = None,
    ocr: ModoOCR = "auto",
) -> Relatorio:
    """Executa extração, conferência, índice e, se pedido, o resumo do Grok."""
    caminho = Path(caminho)
    paginas = extrair_paginas(caminho, ocr=ocr)
    verificacao = verificar_paginas(paginas)
    indice = montar_indice(paginas)
    avisos = [AVISO_PADRAO, AVISO_LGPD]
    ocr_paginas = [p.pagina_pdf for p in paginas if p.origem == "ocr"]
    if ocr_paginas:
        lista = ", ".join(f"p. {n}" for n in ocr_paginas)
        avisos.append(f"OCR (Tesseract, idioma por) aplicado nas páginas: {lista}.")
    carga_resumo = None
    if resumo or mock:
        if mock:
            carga_resumo = resumo_mock(paginas, indice, verificacao)
        else:
            usado = cliente or HttpGrokClient()
            carga_resumo = resumir_com_grok(
                paginas, indice, verificacao, usado
            )
            indice = aplicar_indice_grok(indice, carga_resumo)
        if isinstance(carga_resumo, dict):
            for aviso in carga_resumo.get("avisos") or []:
                if aviso not in avisos:
                    avisos.append(str(aviso))
    return Relatorio(
        arquivo=str(caminho),
        total_paginas=len(paginas),
        paginas=paginas,
        verificacao=verificacao,
        indice=indice,
        resumo=carga_resumo,
        avisos=avisos,
    )


def formatar_texto(relatorio: Relatorio) -> str:
    """Relatório em texto, no espírito da análise de processo integral do escritório."""
    linhas: list[str] = []
    linhas.append("ANÁLISE DE PROCESSO INTEGRAL EM PDF")
    linhas.append(f"Arquivo: {relatorio.arquivo}")
    linhas.append(f"Páginas do PDF: {relatorio.total_paginas}")
    linhas.append(
        "Método: lê o texto de cada página, o rodapé do PJe (Num./ID e Pág.), "
        "confere a sequência das folhas, monta o índice das peças e cita no "
        "formato «ID …, p. …, PDF p. …». O advogado sempre confere."
    )
    linhas.append("")
    ocr_paginas = [p.pagina_pdf for p in relatorio.paginas if p.origem == "ocr"]
    if ocr_paginas:
        lista = ", ".join(f"p. {n}" for n in ocr_paginas)
        linhas.append(f"OCR aplicado em {len(ocr_paginas)} página(s): {lista}.")
        linhas.append("")
    linhas.append("1. VERIFICAÇÃO DE PÁGINAS")
    if relatorio.verificacao:
        for achado in relatorio.verificacao:
            linhas.append(f"- [{achado.tipo}] {achado.mensagem}")
    else:
        linhas.append("- Nenhum problema de paginação, duplicata ou página em branco.")
    linhas.append("")
    linhas.append("2. ÍNDICE DAS PEÇAS")
    if relatorio.indice:
        for peca in relatorio.indice:
            ident = (
                f"Num. {peca.id_documento}" if peca.id_documento else "sem Num./ID"
            )
            linhas.append(f"- {peca.tipo.capitalize()} — {ident}; {peca.citacao()}")
            if peca.titulo and peca.titulo.lower() != peca.tipo:
                linhas.append(f"  Título: {peca.titulo}")
            if peca.confianca or peca.tipo == "indeterminado":
                linhas.append(f"  Confiança: {peca.confianca:.2f}")
            if peca.rotulo_pje:
                linhas.append(f"  Rótulo PJe: {peca.rotulo_pje}")
            if peca.assinado:
                linhas.append(f"  Assinado: {peca.assinado}")
    else:
        linhas.append("- Nenhuma peça identificada.")
    linhas.append("")
    linhas.append("3. RESUMO (Grok)")
    if relatorio.resumo and isinstance(relatorio.resumo, dict):
        texto = (relatorio.resumo.get("resumo") or "").strip()
        if texto:
            linhas.append(texto)
        pontos = relatorio.resumo.get("pontos") or []
        if pontos:
            linhas.append("")
            linhas.append("Pontos com citação:")
            for ponto in pontos:
                if isinstance(ponto, dict):
                    cit = ponto.get("citacao") or formatar_ponto(ponto)
                    linhas.append(f"- {ponto.get('texto', '')} ({cit})")
        indice_grok = relatorio.resumo.get("indice") or []
        if indice_grok:
            linhas.append("")
            linhas.append("Índice devolvido pelo Grok (JSON Schema):")
            for item in indice_grok:
                if isinstance(item, dict):
                    linhas.append(
                        f"- {item.get('tipo', 'documento')}: {item.get('citacao', '')}"
                    )
    else:
        linhas.append(
            "Resumo da API do Grok não solicitado. Use --resumo (ou --mock para o modo offline)."
        )
    linhas.append("")
    linhas.append("4. AVISOS")
    for aviso in relatorio.avisos:
        linhas.append(f"- {aviso}")
    return "\n".join(linhas) + "\n"


def formatar_ponto(ponto: dict[str, Any]) -> str:
    from .modelos import formatar_citacao

    return formatar_citacao(
        ponto.get("id_documento"),
        ponto.get("pagina_documento"),
        int(ponto.get("pagina_pdf") or 0),
    )


def formatar_json(relatorio: Relatorio, *, incluir_texto: bool = False) -> str:
    return json.dumps(
        relatorio.para_dict(incluir_texto=incluir_texto),
        ensure_ascii=False,
        indent=2,
    )
