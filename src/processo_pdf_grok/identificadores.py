
"""Identificadores do PJe e da paginação impressa nas folhas.

O método segue o da análise de processo integral do escritório: o rodapé
típico do PJe traz ``Num. 12345678 - Pág. 2`` (o número é o ID do
documento). Também se reconhecem ``Documento id``, ``Número do documento``,
``ID 12345678``, ``fls. 123`` e ``Página 3 de 10``. A citação junta o ID e
a página do PDF, e, quando existe, a página interna do documento
(``ID 12345678, p. 2, PDF p. 6``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

RE_NUM_PAG = re.compile(r"Num\.\s*(\d+)\s*-\s*Pág\.\s*(\d+)", re.IGNORECASE)
RE_DOCUMENTO_ID = re.compile(
    r"(?:Documento\s*id|N[uú]mero do documento)\s*:?\s*(\d{5,})",
    re.IGNORECASE,
)
RE_ID = re.compile(r"\bID\s+(\d{5,})\b")
RE_FLS = re.compile(r"\bfls?\.\s*(\d+)\b", re.IGNORECASE)
RE_PAGINA_DE = re.compile(
    r"P[aá]gina\s+(\d+)\s+de\s+(\d+)",
    re.IGNORECASE,
)
RE_ASSINADO = re.compile(
    r"Assinado eletronicamente por:\s*(.+)",
    re.IGNORECASE,
)
RE_RODAPE = re.compile(
    r"(Este documento foi gerado|Número do documento|https://pje1g"
    r"|Assinado eletronicamente|Num\.\s*\d+\s*-\s*Pág|^Documento id)",
    re.IGNORECASE,
)

LIMIAR_EM_BRANCO = 30
LIMIAR_ILEGIVEL = 40


@dataclass
class Identificadores:
    id_documento: str | None = None
    pagina_documento: int | None = None
    folha: int | None = None
    pagina_de: tuple[int, int] | None = None
    assinado: str | None = None


def remover_rodape(texto: str) -> str:
    """Remove linhas de rodapé do PJe, como na conferência do escritório."""
    linhas = [linha for linha in texto.splitlines() if not RE_RODAPE.search(linha)]
    return "\n".join(linhas).strip()


def caracteres_uteis(texto: str) -> int:
    """Conta caracteres não brancos do texto útil (sem rodapé)."""
    return len(re.sub(r"\s", "", texto))


def extrair_identificadores(texto: str) -> Identificadores:
    """Lê ID, página do documento, folha e assinatura no texto da página."""
    dados = Identificadores()
    match_num = RE_NUM_PAG.search(texto)
    if match_num:
        dados.id_documento = match_num.group(1)
        dados.pagina_documento = int(match_num.group(2))
    if dados.id_documento is None:
        match_doc = RE_DOCUMENTO_ID.search(texto)
        if match_doc:
            dados.id_documento = match_doc.group(1)
        else:
            match_id = RE_ID.search(texto)
            if match_id:
                dados.id_documento = match_id.group(1)
    match_fls = RE_FLS.search(texto)
    if match_fls:
        dados.folha = int(match_fls.group(1))
    match_pag = RE_PAGINA_DE.search(texto)
    if match_pag:
        dados.pagina_de = (int(match_pag.group(1)), int(match_pag.group(2)))
    match_ass = RE_ASSINADO.search(texto)
    if match_ass:
        dados.assinado = match_ass.group(1).strip()
    return dados
