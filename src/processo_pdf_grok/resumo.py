
"""Resumo e índice estruturados via API do Grok, com modo offline (--mock)."""

from __future__ import annotations

from typing import Any, Protocol

from .indice import indice_para_schema
from .modelos import AchadoVerificacao, Pagina, Peca, formatar_citacao

# Schema enviado em response_format.json_schema (saídas estruturadas da xAI).
ITEM_INDICE = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "tipo": {"type": "string"},
        "titulo": {"type": "string"},
        "id_documento": {"type": ["string", "null"]},
        "pagina_pdf_inicio": {"type": "integer"},
        "pagina_pdf_fim": {"type": "integer"},
        "pagina_documento_inicio": {"type": ["integer", "null"]},
        "pagina_documento_fim": {"type": ["integer", "null"]},
        "citacao": {"type": "string"},
    },
    "required": [
        "tipo",
        "titulo",
        "id_documento",
        "pagina_pdf_inicio",
        "pagina_pdf_fim",
        "pagina_documento_inicio",
        "pagina_documento_fim",
        "citacao",
    ],
}

ITEM_PONTO = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "texto": {"type": "string"},
        "id_documento": {"type": ["string", "null"]},
        "pagina_documento": {"type": ["integer", "null"]},
        "pagina_pdf": {"type": "integer"},
        "citacao": {
            "type": "string",
            "description": "Formato do escritório: 'ID 88001001, p. 2, PDF p. 6'.",
        },
    },
    "required": [
        "texto",
        "id_documento",
        "pagina_documento",
        "pagina_pdf",
        "citacao",
    ],
}

SCHEMA_ANALISE = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "resumo": {
            "type": "string",
            "description": (
                "Síntese do processo, sempre citando ID do PJe e página do PDF."
            ),
        },
        "pontos": {
            "type": "array",
            "items": ITEM_PONTO,
        },
        "indice": {
            "type": "array",
            "items": ITEM_INDICE,
            "description": "Índice das peças, com ID e páginas.",
        },
        "avisos": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": ["resumo", "pontos", "indice", "avisos"],
}

SISTEMA = """Você é um assistente jurídico que resume um processo judicial brasileiro a partir de um inventário de páginas e peças já conferido por um programa. Regras:
1. Cite sempre o ID do documento no PJe e a página do PDF, no formato «ID 88001001, p. 2, PDF p. 6». Se não houver ID, use só «PDF p. N».
2. Não invente IDs, páginas, nomes, datas, valores ou fatos que não estejam no inventário ou nos trechos fornecidos.
3. Não trate o resumo como parecer definitivo: o advogado sempre confere.
4. Responda apenas no JSON do schema, com resumo, pontos (cada um com citação), índice das peças e avisos (lacunas, páginas em branco, duplicatas).
5. O índice deve repetir os IDs e o intervalo de páginas já identificados, corrigindo só o tipo da peça se o texto deixar isso claro."""


class ClienteJSON(Protocol):
    def completar_json(
        self,
        mensagens: list[dict[str, str]],
        *,
        schema: dict[str, Any],
        nome_schema: str = "resposta",
        model: str | None = None,
    ) -> dict[str, Any]:
        ...


LIMITE_TRECHO = 500
LIMITE_PAGINAS_ENVIO = 40


def _inventario(
    paginas: list[Pagina],
    pecas: list[Peca],
    verificacao: list[AchadoVerificacao],
) -> str:
    linhas = ["# Índice das peças (heurística local)", ""]
    for peca in pecas:
        ident = peca.id_documento or "sem ID"
        linhas.append(
            f"- {peca.tipo}: Num./ID {ident}; {peca.citacao()}; título: {peca.titulo}"
        )
    linhas += ["", "# Conferência de páginas", ""]
    if verificacao:
        for achado in verificacao:
            linhas.append(f"- [{achado.tipo}] {achado.mensagem}")
    else:
        linhas.append("- Nenhum problema de paginação foi apontado.")
    linhas += ["", "# Trechos das páginas (texto sem rodapé)", ""]
    # Prioriza a primeira página de cada peça e páginas com achados.
    prioridades = {peca.pagina_pdf_inicio for peca in pecas}
    for achado in verificacao:
        prioridades.update(achado.paginas_pdf)
    escolhidas: list[Pagina] = []
    for pagina in paginas:
        if pagina.pagina_pdf in prioridades or len(escolhidas) < LIMITE_PAGINAS_ENVIO:
            if pagina not in escolhidas:
                escolhidas.append(pagina)
        if len(escolhidas) >= LIMITE_PAGINAS_ENVIO:
            break
    for pagina in escolhidas:
        trecho = (pagina.texto_sem_rodape or "").strip().replace("\n", " ")
        if len(trecho) > LIMITE_TRECHO:
            trecho = trecho[:LIMITE_TRECHO] + "…"
        linhas.append(f"- {pagina.citacao()}: {trecho or '[sem texto]'}")
    return "\n".join(linhas)


def resumo_mock(
    paginas: list[Pagina],
    pecas: list[Peca],
    verificacao: list[AchadoVerificacao],
) -> dict[str, Any]:
    """Gera um resumo estruturado sem chamar a API (modo offline)."""
    pontos: list[dict[str, Any]] = []
    frases = []
    for peca in pecas:
        ident = f"Num. {peca.id_documento}" if peca.id_documento else "sem ID PJe"
        frases.append(f"{peca.tipo} ({ident}, {peca.citacao()})")
        pontos.append(
            {
                "texto": f"{peca.tipo.capitalize()} no PDF ({peca.titulo}).",
                "id_documento": peca.id_documento,
                "pagina_documento": peca.pagina_documento_inicio,
                "pagina_pdf": peca.pagina_pdf_inicio,
                "citacao": formatar_citacao(
                    peca.id_documento,
                    peca.pagina_documento_inicio,
                    peca.pagina_pdf_inicio,
                ),
            }
        )
    avisos = [achado.mensagem for achado in verificacao]
    avisos.append("Modo offline (--mock): este resumo não passou pela API do Grok.")
    avisos.append("O advogado sempre confere.")
    corpo = (
        "Processo fictício de exemplo com "
        + f"{len(paginas)} páginas e {len(pecas)} peças: "
        + "; ".join(frases)
        + ". O advogado sempre confere."
    )
    return {
        "resumo": corpo,
        "pontos": pontos,
        "indice": indice_para_schema(pecas),
        "avisos": avisos,
    }


def resumir_com_grok(
    paginas: list[Pagina],
    pecas: list[Peca],
    verificacao: list[AchadoVerificacao],
    cliente: ClienteJSON,
    *,
    model: str | None = None,
) -> dict[str, Any]:
    """Chama a API do Grok com JSON Schema e devolve o objeto validado na origem."""
    inventario = _inventario(paginas, pecas, verificacao)
    mensagens = [
        {"role": "system", "content": SISTEMA},
        {
            "role": "user",
            "content": (
                "Resuma o processo abaixo. Use apenas estes dados. "
                "Cite ID e página do PDF em cada ponto.\n\n"
                + inventario
            ),
        },
    ]
    return cliente.completar_json(
        mensagens,
        schema=SCHEMA_ANALISE,
        nome_schema="analise_processo",
        model=model,
    )
