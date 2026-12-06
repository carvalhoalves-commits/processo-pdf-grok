
"""Índice das peças por heurística, agrupadas pelo ID do PJe.

Cada documento do PJe (um ``Num.``/ID) vira uma entrada. O tipo é
classificado pelo texto das primeiras páginas: petição inicial,
contestação, réplica, decisão, sentença, acórdão, intimação, certidão
ou procuração.
"""

from __future__ import annotations

import re
from collections import defaultdict

from .modelos import Pagina, Peca

# A ordem importa: padrões mais específicos vêm primeiro.
TIPOS: list[tuple[str, re.Pattern[str]]] = [
    ("petição inicial", re.compile(r"peti[cç][aã]o\s+inicial", re.IGNORECASE)),
    ("procuração", re.compile(r"procura[cç][aã]o", re.IGNORECASE)),
    ("contestação", re.compile(r"contesta[cç][aã]o", re.IGNORECASE)),
    ("réplica", re.compile(r"\br[ée]plica\b", re.IGNORECASE)),
    ("acórdão", re.compile(r"ac[óo]rd[aã]o", re.IGNORECASE)),
    ("sentença", re.compile(r"senten[cç]a", re.IGNORECASE)),
    ("intimação", re.compile(r"intima[cç][aã]o", re.IGNORECASE)),
    ("certidão", re.compile(r"certid[aã]o", re.IGNORECASE)),
    ("decisão", re.compile(r"\bdecis[aã]o\b|\bdespacho\b", re.IGNORECASE)),
]


def _classificar(texto: str) -> tuple[str, str]:
    linhas = [lin.strip() for lin in texto.splitlines() if lin.strip()]
    # Prefere o título (linhas curtas do começo), para não classificar
    # "réplica à contestação" como contestação nem "teor do acórdão" como acórdão.
    for linha in linhas[:6]:
        if len(linha) > 80:
            continue
        for tipo, padrao in TIPOS:
            if padrao.search(linha):
                return tipo, re.sub(r"\s+", " ", linha)[:120]
    amostra = "\n".join(linhas)[:2500]
    for tipo, padrao in TIPOS:
        if padrao.search(amostra):
            linha = next(
                (
                    lin.strip()
                    for lin in linhas
                    if padrao.search(lin)
                ),
                tipo.capitalize(),
            )
            return tipo, re.sub(r"\s+", " ", linha)[:120]
    return "documento", "Documento"


def _peca_de_grupo(grupo: list[Pagina], tipo: str | None = None, titulo: str | None = None) -> Peca:
    grupo = sorted(grupo, key=lambda p: p.pagina_pdf)
    texto = "\n".join(p.texto_sem_rodape or p.texto for p in grupo[:3])
    tipo_h, titulo_h = _classificar(texto)
    pags_doc = [p.pagina_documento for p in grupo if p.pagina_documento is not None]
    assinado = next((p.assinado for p in reversed(grupo) if p.assinado), None)
    return Peca(
        tipo=tipo or tipo_h,
        titulo=titulo or titulo_h,
        id_documento=grupo[0].id_documento,
        pagina_pdf_inicio=grupo[0].pagina_pdf,
        pagina_pdf_fim=grupo[-1].pagina_pdf,
        pagina_documento_inicio=min(pags_doc) if pags_doc else None,
        pagina_documento_fim=max(pags_doc) if pags_doc else None,
        assinado=assinado,
    )


def montar_indice(paginas: list[Pagina]) -> list[Peca]:
    """Agrupa as páginas por ID do PJe e classifica cada peça."""
    pecas: list[Peca] = []
    atual: list[Pagina] = []
    id_atual: str | None | object = object()

    def descarregar() -> None:
        if atual:
            pecas.append(_peca_de_grupo(atual))

    for pagina in paginas:
        chave = pagina.id_documento
        if chave != id_atual:
            descarregar()
            atual = [pagina]
            id_atual = chave
        else:
            atual.append(pagina)
    descarregar()
    return pecas


def indice_para_schema(pecas: list[Peca]) -> list[dict]:
    """Serializa o índice no formato do JSON Schema enviado à API do Grok."""
    return [
        {
            "tipo": peca.tipo,
            "titulo": peca.titulo,
            "id_documento": peca.id_documento,
            "pagina_pdf_inicio": peca.pagina_pdf_inicio,
            "pagina_pdf_fim": peca.pagina_pdf_fim,
            "pagina_documento_inicio": peca.pagina_documento_inicio,
            "pagina_documento_fim": peca.pagina_documento_fim,
            "citacao": peca.citacao(),
        }
        for peca in pecas
    ]
