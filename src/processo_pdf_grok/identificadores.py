
"""Identificadores do PJe e da paginação impressa nas folhas.

O rodapé típico do PJe traz ``Num. 12345678 - Pág. 2`` (o número é o ID
do documento). Também se reconhecem ``Documento id``, ``Número do
documento``, o rótulo de tipo após o ID (``Documento id … - Despacho``),
``ID 12345678``, ``fls. 123`` e variações de ``Página 3 de 10`` /
``Pág.: 3 de 10`` / ``Pág. 3/10``. A citação junta o ID e a página do
PDF (``ID 12345678, p. 2, PDF p. 6``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

RE_NUM_PAG = re.compile(
    r"Num\.\s*(\d+)\s*-\s*Pág\.\s*(\d+)",
    re.IGNORECASE,
)
# Extração cortada: "Num. 12345678 - Pá" ou "Num. 12345678 - Pág"
RE_NUM_TRUNCADO = re.compile(
    r"Num\.\s*(\d+)\s*-\s*Pá[g.]?",
    re.IGNORECASE,
)
RE_DOCUMENTO_ID = re.compile(
    r"(?:Documento\s*id|N[uú]mero do documento)\s*:?\s*(\d{5,})",
    re.IGNORECASE,
)
RE_DOCUMENTO_ROTULO = re.compile(
    r"Documento\s*id\s*(\d{5,})\s*-\s*(.+)",
    re.IGNORECASE,
)
RE_ID = re.compile(r"\bID\s+(\d{5,})\b")
RE_FLS = re.compile(r"\bfls?\.\s*(\d+)\b", re.IGNORECASE)
RE_PAGINA_DE = re.compile(
    r"P[aá]gina\s+(\d+)\s+de\s+(\d+)",
    re.IGNORECASE,
)
RE_PAG_DE = re.compile(
    r"P[aá]g\.\s*:?\s*(\d+)\s*(?:de|/)\s*(\d+)",
    re.IGNORECASE,
)
RE_PAG_BARRA = re.compile(
    r"\bPAG\.\s*:?\s*(\d+)\s*/\s*(\d+)\b",
    re.IGNORECASE,
)
RE_ASSINADO = re.compile(
    r"Assinado eletronicamente por:\s*(.+)",
    re.IGNORECASE,
)
RE_RODAPE = re.compile(
    r"(Este documento foi gerado|N[uú]mero do documento|https://pje"
    r"|Assinado eletronicamente|Num\.\s*\d+\s*-\s*Pá|^Documento id)",
    re.IGNORECASE,
)
# "Volume (…_VOL_…)" não é tipo de peça.
RE_ROTULO_IGNORAR = re.compile(r"^\s*volume\b", re.IGNORECASE)

LIMIAR_EM_BRANCO = 30
LIMIAR_ILEGIVEL = 40


@dataclass
class Identificadores:
    id_documento: str | None = None
    pagina_documento: int | None = None
    folha: int | None = None
    pagina_de: tuple[int, int] | None = None
    assinado: str | None = None
    rotulo_pje: str | None = None


def remover_rodape(texto: str) -> str:
    """Remove linhas de rodapé do PJe, como na conferência do escritório."""
    linhas = [linha for linha in texto.splitlines() if not RE_RODAPE.search(linha)]
    return "\n".join(linhas).strip()


def caracteres_uteis(texto: str) -> int:
    """Conta caracteres não brancos do texto útil (sem rodapé)."""
    return len(re.sub(r"\s", "", texto))


def _limpar_rotulo(rotulo: str) -> str | None:
    texto = re.sub(r"\s+", " ", rotulo).strip()
    if not texto or RE_ROTULO_IGNORAR.match(texto):
        return None
    # Corta lixo após o rótulo curto (URLs, etc.).
    texto = re.split(r"\s{2,}|\s+https?://", texto, maxsplit=1)[0].strip()
    if len(texto) > 80:
        texto = texto[:80].rstrip()
    return texto or None


def extrair_identificadores(texto: str) -> Identificadores:
    """Lê ID, página do documento, folha, rótulo PJe e assinatura."""
    dados = Identificadores()
    match_num = RE_NUM_PAG.search(texto)
    if match_num:
        dados.id_documento = match_num.group(1)
        dados.pagina_documento = int(match_num.group(2))
    elif (match_tr := RE_NUM_TRUNCADO.search(texto)):
        dados.id_documento = match_tr.group(1)
    if dados.id_documento is None:
        match_doc = RE_DOCUMENTO_ID.search(texto)
        if match_doc:
            dados.id_documento = match_doc.group(1)
        else:
            match_id = RE_ID.search(texto)
            if match_id:
                dados.id_documento = match_id.group(1)
    match_rotulo = RE_DOCUMENTO_ROTULO.search(texto)
    if match_rotulo:
        if dados.id_documento is None:
            dados.id_documento = match_rotulo.group(1)
        dados.rotulo_pje = _limpar_rotulo(match_rotulo.group(2))
    match_fls = RE_FLS.search(texto)
    if match_fls:
        dados.folha = int(match_fls.group(1))
    for padrao in (RE_PAGINA_DE, RE_PAG_DE, RE_PAG_BARRA):
        match_pag = padrao.search(texto)
        if match_pag:
            dados.pagina_de = (int(match_pag.group(1)), int(match_pag.group(2)))
            if dados.pagina_documento is None:
                dados.pagina_documento = int(match_pag.group(1))
            break
    match_ass = RE_ASSINADO.search(texto)
    if match_ass:
        dados.assinado = match_ass.group(1).strip()
    return dados


def fundir_identificadores(*vários: Identificadores) -> Identificadores:
    """Preenche campos vazios com os de outras extrações da mesma página."""
    final = Identificadores()
    for dados in vários:
        if final.id_documento is None:
            final.id_documento = dados.id_documento
        if final.pagina_documento is None:
            final.pagina_documento = dados.pagina_documento
        if final.folha is None:
            final.folha = dados.folha
        if final.pagina_de is None:
            final.pagina_de = dados.pagina_de
        if final.assinado is None:
            final.assinado = dados.assinado
        if final.rotulo_pje is None:
            final.rotulo_pje = dados.rotulo_pje
    return final
