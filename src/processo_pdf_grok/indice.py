
"""Índice das peças, agrupadas pelo ID do PJe, com confiança.

A classificação combina o rótulo do rodapé do PJe (``Documento id … -
Sentença``), títulos curtos no começo da peça e palavras-chave
ponderadas. Se a confiança for baixa ou houver empate, o tipo fica
``indeterminado`` em vez de um chute.
"""

from __future__ import annotations

import re
from typing import Any

from .modelos import Pagina, Peca

# Padrões mais específicos primeiro, para o desempate quando os pesos empatam.
PADROES: list[tuple[str, re.Pattern[str]]] = [
    ("petição inicial", re.compile(r"peti[cç][aã]o\s+inicial", re.IGNORECASE)),
    ("petição intercorrente", re.compile(r"peti[cç][aã]o\s+intercorrente", re.IGNORECASE)),
    ("embargos de declaração", re.compile(r"embargos\s+de\s+declara[cç][aã]o", re.IGNORECASE)),
    ("ata de audiência", re.compile(r"ata\s+de\s+audi[eê]ncia", re.IGNORECASE)),
    ("contrarrazões", re.compile(r"contrarraz[oõ]es", re.IGNORECASE)),
    ("contestação", re.compile(r"contesta[cç][aã]o", re.IGNORECASE)),
    ("procuração", re.compile(r"procura[cç][aã]o", re.IGNORECASE)),
    ("réplica", re.compile(r"\br[ée]plica\b", re.IGNORECASE)),
    ("acórdão", re.compile(r"ac[óo]rd[aã]o", re.IGNORECASE)),
    ("sentença", re.compile(r"senten[cç]a", re.IGNORECASE)),
    ("intimação", re.compile(r"intima[cç][aã]o", re.IGNORECASE)),
    ("certidão", re.compile(r"certid[aã]o", re.IGNORECASE)),
    ("despacho", re.compile(r"\bdespacho\b", re.IGNORECASE)),
    ("decisão", re.compile(r"\bdecis[aã]o\b", re.IGNORECASE)),
    ("recurso", re.compile(r"\brecursos?\b", re.IGNORECASE)),
    ("laudo", re.compile(r"\blaudo\b", re.IGNORECASE)),
    ("ofício", re.compile(r"\bof[ií]cio\b", re.IGNORECASE)),
    ("alvará", re.compile(r"\balvar[aá]\b", re.IGNORECASE)),
    ("extrato", re.compile(r"\bextrato\b", re.IGNORECASE)),
    ("parecer", re.compile(r"\bparecer\b", re.IGNORECASE)),
    ("recibo", re.compile(r"\brecibo\b", re.IGNORECASE)),
    ("manifestação", re.compile(r"manifesta[cç][aã]o", re.IGNORECASE)),
]

# Normaliza rótulos do rodapé PJe para o tipo canônico.
def _tipo_do_rotulo(rotulo: str) -> str | None:
    texto = rotulo.strip().lower()
    texto = re.sub(r"\s+", " ", texto)
    # remove complemento entre parênteses: "Extrato (Depósitos Judiciais)"
    base = re.sub(r"\s*\(.*\)\s*$", "", texto).strip()
    for tipo, padrao in PADROES:
        if padrao.search(base) or padrao.search(texto):
            return tipo
    return None


LIMIAR_CONFIANCA = 0.45
MARGEM_EMPATE = 0.15


def classificar_texto(
    texto: str,
    *,
    rotulo_pje: str | None = None,
) -> tuple[str, str, float]:
    """Devolve ``(tipo, título, confiança)``.

    Confiança 0–1. Abaixo do limiar, ou em empate próximo, o tipo é
    ``indeterminado``.
    """
    linhas = [lin.strip() for lin in texto.splitlines() if lin.strip()]
    titulo = (linhas[0][:120] if linhas else "Documento")
    pontos: dict[str, float] = {}

    if rotulo_pje:
        tipo_rotulo = _tipo_do_rotulo(rotulo_pje)
        if tipo_rotulo:
            pontos[tipo_rotulo] = pontos.get(tipo_rotulo, 0.0) + 0.95
            titulo = rotulo_pje.strip()[:120]

    # Títulos curtos no começo da peça valem muito mais que o corpo.
    for linha in linhas[:6]:
        if len(linha) > 80:
            continue
        for tipo, padrao in PADROES:
            if padrao.search(linha):
                pontos[tipo] = pontos.get(tipo, 0.0) + 0.85
                if titulo == (linhas[0][:120] if linhas else "Documento"):
                    titulo = re.sub(r"\s+", " ", linha)[:120]
                break  # um tipo por linha de título

    amostra = "\n".join(linhas)[:2500]
    if amostra:
        for tipo, padrao in PADROES:
            achados = list(padrao.finditer(amostra))
            if achados:
                # Menções no corpo pesam pouco, para não classificar
                # "réplica à contestação" como contestação.
                pontos[tipo] = pontos.get(tipo, 0.0) + min(0.25, 0.12 * len(achados))

    if not pontos:
        return "indeterminado", titulo, 0.0

    ordenado = sorted(pontos.items(), key=lambda item: (-item[1], item[0]))
    melhor_tipo, melhor = ordenado[0]
    segundo = ordenado[1][1] if len(ordenado) > 1 else 0.0
    # Normaliza para no máximo 1.
    confianca = min(1.0, melhor)
    if confianca < LIMIAR_CONFIANCA:
        return "indeterminado", titulo, confianca
    if segundo > 0 and (confianca - segundo) < MARGEM_EMPATE and confianca < 0.85:
        return "indeterminado", titulo, confianca
    return melhor_tipo, titulo, round(confianca, 3)


def _peca_de_grupo(grupo: list[Pagina]) -> Peca:
    grupo = sorted(grupo, key=lambda p: p.pagina_pdf)
    texto = "\n".join(p.texto_sem_rodape or p.texto for p in grupo[:3])
    rotulo = next((p.rotulo_pje for p in grupo if p.rotulo_pje), None)
    tipo, titulo, confianca = classificar_texto(texto, rotulo_pje=rotulo)
    pags_doc = [p.pagina_documento for p in grupo if p.pagina_documento is not None]
    assinado = next((p.assinado for p in reversed(grupo) if p.assinado), None)
    return Peca(
        tipo=tipo,
        titulo=titulo,
        id_documento=grupo[0].id_documento,
        pagina_pdf_inicio=grupo[0].pagina_pdf,
        pagina_pdf_fim=grupo[-1].pagina_pdf,
        pagina_documento_inicio=min(pags_doc) if pags_doc else None,
        pagina_documento_fim=max(pags_doc) if pags_doc else None,
        assinado=assinado,
        confianca=confianca,
        rotulo_pje=rotulo,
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


def aplicar_indice_grok(pecas: list[Peca], carga: dict[str, Any] | None) -> list[Peca]:
    """Usa o índice estruturado do Grok só para peças ainda indeterminadas."""
    if not carga or not isinstance(carga.get("indice"), list):
        return pecas
    por_id: dict[str, str] = {}
    por_pagina: dict[int, str] = {}
    for item in carga["indice"]:
        if not isinstance(item, dict):
            continue
        tipo = (item.get("tipo") or "").strip().lower()
        if not tipo or tipo in {"documento", "indeterminado"}:
            continue
        if item.get("id_documento"):
            por_id[str(item["id_documento"])] = tipo
        inicio = item.get("pagina_pdf_inicio")
        if isinstance(inicio, int):
            por_pagina[inicio] = tipo
    ajustadas: list[Peca] = []
    for peca in pecas:
        if peca.tipo != "indeterminado" and peca.confianca >= 0.6:
            ajustadas.append(peca)
            continue
        sugerido = None
        if peca.id_documento and peca.id_documento in por_id:
            sugerido = por_id[peca.id_documento]
        elif peca.pagina_pdf_inicio in por_pagina:
            sugerido = por_pagina[peca.pagina_pdf_inicio]
        if sugerido:
            ajustadas.append(
                Peca(
                    tipo=sugerido,
                    titulo=peca.titulo,
                    id_documento=peca.id_documento,
                    pagina_pdf_inicio=peca.pagina_pdf_inicio,
                    pagina_pdf_fim=peca.pagina_pdf_fim,
                    pagina_documento_inicio=peca.pagina_documento_inicio,
                    pagina_documento_fim=peca.pagina_documento_fim,
                    assinado=peca.assinado,
                    confianca=max(peca.confianca, 0.7),
                    rotulo_pje=peca.rotulo_pje,
                )
            )
        else:
            ajustadas.append(peca)
    return ajustadas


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
            "confianca": peca.confianca,
        }
        for peca in pecas
    ]
