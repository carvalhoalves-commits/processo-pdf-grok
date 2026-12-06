
"""Conferência da sequência das folhas e dos IDs do PJe.

Detecta páginas em branco ou ilegíveis, páginas sem ID, lacunas,
duplicatas e folhas fora de ordem na paginação de cada documento
(``Num. … - Pág. …``), além de conteúdo exatamente repetido.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict

from .modelos import AchadoVerificacao, Pagina


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip().lower()


def _hash_conteudo(texto: str) -> str:
    normal = _normalizar(texto)
    return hashlib.sha256(normal.encode("utf-8")).hexdigest()


def verificar_paginas(paginas: list[Pagina]) -> list[AchadoVerificacao]:
    """Percorre as páginas e devolve a lista de achados."""
    achados: list[AchadoVerificacao] = []

    for pagina in paginas:
        if pagina.em_branco:
            achados.append(
                AchadoVerificacao(
                    tipo="em_branco",
                    mensagem=(
                        f"{pagina.citacao()} parece em branco (pouco ou nenhum texto). "
                        "Se for digitalização, sugere-se OCR."
                    ),
                    paginas_pdf=[pagina.pagina_pdf],
                    id_documento=pagina.id_documento,
                    paginas_documento=(
                        [pagina.pagina_documento]
                        if pagina.pagina_documento is not None
                        else []
                    ),
                )
            )
        elif pagina.ilegivel:
            achados.append(
                AchadoVerificacao(
                    tipo="ilegivel",
                    mensagem=(
                        f"{pagina.citacao()} tem pouco texto extraível "
                        f"({pagina.caracteres_uteis} caracteres). Sugere-se OCR."
                    ),
                    paginas_pdf=[pagina.pagina_pdf],
                    id_documento=pagina.id_documento,
                    paginas_documento=(
                        [pagina.pagina_documento]
                        if pagina.pagina_documento is not None
                        else []
                    ),
                )
            )
        if pagina.id_documento is None:
            achados.append(
                AchadoVerificacao(
                    tipo="sem_id",
                    mensagem=(
                        f"PDF p. {pagina.pagina_pdf} não traz identificação PJe "
                        "(Num./ID)."
                    ),
                    paginas_pdf=[pagina.pagina_pdf],
                )
            )

    por_documento: dict[str, list[Pagina]] = defaultdict(list)
    for pagina in paginas:
        if pagina.id_documento and pagina.pagina_documento is not None:
            por_documento[pagina.id_documento].append(pagina)

    for doc_id, grupo in por_documento.items():
        pares = [(p.pagina_documento, p.pagina_pdf) for p in grupo]
        vistos: dict[int, list[int]] = defaultdict(list)
        for pag_doc, pag_pdf in pares:
            assert pag_doc is not None
            vistos[pag_doc].append(pag_pdf)
        for pag_doc, lista_pdf in sorted(vistos.items()):
            if len(lista_pdf) > 1:
                cit = ", ".join(f"PDF p. {n}" for n in lista_pdf)
                achados.append(
                    AchadoVerificacao(
                        tipo="duplicata_numeracao",
                        mensagem=(
                            f"ID {doc_id}, p. {pag_doc} aparece mais de uma vez "
                            f"({cit})."
                        ),
                        paginas_pdf=lista_pdf,
                        id_documento=doc_id,
                        paginas_documento=[pag_doc],
                    )
                )

        sequencia = [p.pagina_documento for p in grupo if p.pagina_documento is not None]
        if sequencia != sorted(sequencia):
            ordem = ", ".join(
                f"p. {p.pagina_documento} (PDF p. {p.pagina_pdf})" for p in grupo
            )
            achados.append(
                AchadoVerificacao(
                    tipo="fora_de_ordem",
                    mensagem=(
                        f"ID {doc_id}: as páginas do documento estão fora de ordem "
                        f"no PDF ({ordem})."
                    ),
                    paginas_pdf=[p.pagina_pdf for p in grupo],
                    id_documento=doc_id,
                    paginas_documento=list(sequencia),
                )
            )

        presentes = sorted(vistos)
        if presentes:
            esperado = range(presentes[0], presentes[-1] + 1)
            faltando = [n for n in esperado if n not in vistos]
            if faltando:
                falta = ", ".join(f"p. {n}" for n in faltando)
                achados.append(
                    AchadoVerificacao(
                        tipo="lacuna",
                        mensagem=(
                            f"ID {doc_id}: lacuna na paginação do documento "
                            f"({falta} ausente entre p. {presentes[0]} e "
                            f"p. {presentes[-1]})."
                        ),
                        paginas_pdf=[p.pagina_pdf for p in grupo],
                        id_documento=doc_id,
                        paginas_documento=faltando,
                    )
                )

    por_hash: dict[str, list[Pagina]] = defaultdict(list)
    for pagina in paginas:
        if pagina.em_branco:
            continue
        chave = _hash_conteudo(pagina.texto_sem_rodape or pagina.texto)
        if not _normalizar(pagina.texto_sem_rodape or pagina.texto):
            continue
        por_hash[chave].append(pagina)
    for grupo in por_hash.values():
        if len(grupo) > 1:
            refs = ", ".join(p.citacao() for p in grupo)
            achados.append(
                AchadoVerificacao(
                    tipo="conteudo_duplicado",
                    mensagem=f"Conteúdo exatamente repetido em {refs}.",
                    paginas_pdf=[p.pagina_pdf for p in grupo],
                    id_documento=grupo[0].id_documento,
                )
            )

    return achados
