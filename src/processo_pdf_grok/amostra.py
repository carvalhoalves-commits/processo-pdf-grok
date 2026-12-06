
"""Gera um PDF fictício de processo, com lacuna, duplicata e página em branco.

Nenhum dado de processo real é usado. Os IDs (faixa 88001xxx) e as partes
(Fulano de Tal, Empresa Exemplo Ltda.) existem só para demonstrar o método.
"""

from __future__ import annotations

from pathlib import Path

LARGURA, ALTURA = 595.27, 841.89  # A4 em pontos


def _rodape(c, doc_id: str, pag_doc: int, y: float = 36) -> None:
    c.setFont("Times-Roman", 9)
    c.drawString(40, y, f"Num. {doc_id} - Pág. {pag_doc}")
    c.drawRightString(
        LARGURA - 40,
        y,
        f"Documento id {doc_id}",
    )


def _assinatura(c, nome: str = "USUÁRIO FICTÍCIO - 15/03/2024 10:00:00") -> None:
    c.setFont("Times-Roman", 8)
    c.drawString(40, 50, f"Assinado eletronicamente por: {nome}")


def _titulo(c, texto: str, y: float = 780) -> float:
    c.setFont("Times-Bold", 14)
    c.drawCentredString(LARGURA / 2, y, texto)
    return y - 28


def _paragrafos(c, linhas: list[str], y: float, tamanho: int = 11) -> float:
    c.setFont("Times-Roman", tamanho)
    for linha in linhas:
        c.drawString(50, y, linha)
        y -= 16
    return y


def gerar_amostra(caminho: str | Path) -> Path:
    """Escreve o PDF fictício e devolve o caminho."""
    try:
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise SystemExit(
            "Para gerar a amostra, instale o extra: pip install 'processo-pdf-grok[amostra]'"
        ) from exc

    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(caminho), pagesize=(LARGURA, ALTURA))

    # PDF p. 1 — capa, sem Num./ID (como às vezes ocorre no export do PJe).
    c.setFont("Times-Bold", 16)
    c.drawCentredString(LARGURA / 2, 720, "PROCESSO FICTÍCIO — EXEMPLO")
    c.setFont("Times-Roman", 11)
    _paragrafos(
        c,
        [
            "Este PDF é integralmente fictício e serve só para demonstrar a ferramenta.",
            "Não corresponde a nenhum processo real.",
            "Número fictício: 0000000-00.2024.8.05.0000",
            "Autor: Fulano de Tal    Ré: Empresa Exemplo Ltda.",
            "Página 1 de 18 (capa, sem rodapé Num./ID).",
        ],
        660,
    )
    c.showPage()

    # PDF p. 2 — ainda sem ID.
    _paragrafos(
        c,
        [
            "CERTIDÃO DE AUTUAÇÃO (FICTÍCIA)",
            "Certifico que estes autos fictícios foram organizados apenas para teste",
            "de conferência de folhas, índice de peças e citação de IDs do PJe.",
            "Página 2 de 18, ainda sem identificação Num./ID.",
        ],
        720,
    )
    c.showPage()

    # Petição inicial — ID 88001001, pp. 1-3 (PDF 3-5)
    inicial = "88001001"
    y = _titulo(c, "PETIÇÃO INICIAL")
    y = _paragrafos(
        c,
        [
            "Processo fictício nº 0000000-00.2024.8.05.0000",
            "Fulano de Tal, qualificação fictícia, propõe ação em face de",
            "Empresa Exemplo Ltda., também fictícia, pelos fatos que seguem.",
            "fls. 1 — início da petição inicial de demonstração.",
        ],
        y,
    )
    _assinatura(c)
    _rodape(c, inicial, 1)
    c.showPage()

    y = _paragrafos(
        c,
        [
            "Dos fatos (continuação fictícia). O autor alega inadimplemento",
            "contratual meramente ilustrativo, sem qualquer base em caso real.",
            "Pedido: procedência do pedido, também fictício.",
            "fls. 2",
        ],
        720,
    )
    _assinatura(c)
    _rodape(c, inicial, 2)
    c.showPage()

    y = _paragrafos(
        c,
        [
            "Do direito e dos pedidos finais da petição inicial fictícia.",
            "Dá-se à causa o valor de R$ 1.000,00, apenas para o exemplo.",
            "Termos em que pede deferimento. fls. 3",
        ],
        720,
    )
    _assinatura(c)
    _rodape(c, inicial, 3)
    c.showPage()

    # Contestação — ID 88001002, Pág. 1, 2 e 4 (lacuna: falta a Pág. 3)
    contest = "88001002"
    y = _titulo(c, "CONTESTAÇÃO")
    y = _paragrafos(
        c,
        [
            "Empresa Exemplo Ltda. apresenta contestação nos autos fictícios.",
            "Impugna os fatos da inicial, apenas para fins de demonstração.",
            "Página 1 de 4 deste documento (a página 3 será omitida de propósito).",
        ],
        y,
    )
    _assinatura(c, "ADVOGADO FICTÍCIO - 20/04/2024 11:00:00")
    _rodape(c, contest, 1)
    c.showPage()

    y = _paragrafos(
        c,
        [
            "Continuação da contestação fictícia (Pág. 2).",
            "Preliminar igualmente inventada e mérito genérico de improcedência.",
        ],
        720,
    )
    _assinatura(c, "ADVOGADO FICTÍCIO - 20/04/2024 11:00:00")
    _rodape(c, contest, 2)
    c.showPage()

    # Pág. 4, pulando a 3 — lacuna proposital
    y = _paragrafos(
        c,
        [
            "Encerramento da contestação fictícia (Pág. 4; a Pág. 3 não foi juntada).",
            "Pede-se a improcedência. Esta lacuna deve ser apontada pela ferramenta.",
        ],
        720,
    )
    _assinatura(c, "ADVOGADO FICTÍCIO - 20/04/2024 11:00:00")
    _rodape(c, contest, 4)
    c.showPage()

    # PDF p. 9 — página em branco, com rodapé de outro ID
    _rodape(c, "88001000", 1)
    c.showPage()

    # Réplica — 88001003
    y = _titulo(c, "RÉPLICA")
    y = _paragrafos(
        c,
        [
            "O autor apresenta réplica à contestação, em caráter exclusivamente",
            "demonstrativo. Nega as preliminares fictícias.",
        ],
        y,
    )
    _assinatura(c)
    _rodape(c, "88001003", 1)
    c.showPage()

    y = _paragrafos(c, ["Continuação da réplica fictícia (Pág. 2)."], 720)
    _assinatura(c)
    _rodape(c, "88001003", 2)
    c.showPage()

    # Procuração — 88001004
    y = _titulo(c, "PROCURAÇÃO")
    y = _paragrafos(
        c,
        [
            "Fulano de Tal nomeia advogado fictício, com os poderes da cláusula",
            "ad judicia, apenas neste exemplo.",
        ],
        y,
    )
    _assinatura(c, "FULANO DE TAL - 10/03/2024 09:00:00")
    _rodape(c, "88001004", 1)
    c.showPage()

    # Decisão — 88001005
    y = _titulo(c, "DECISÃO")
    y = _paragrafos(
        c,
        [
            "Decisão interlocutória fictícia. Defere-se a produção de prova",
            "documental tão-somente para ilustrar o índice de peças.",
        ],
        y,
    )
    _assinatura(c, "JUÍZO FICTÍCIO - 02/05/2024 16:00:00")
    _rodape(c, "88001005", 1)
    c.showPage()

    # Sentença — 88001006 (esta página será duplicada em seguida)
    def _desenhar_sentenca() -> None:
        _titulo(c, "SENTENÇA")
        _paragrafos(
            c,
            [
                "Sentença fictícia. Julga-se procedente em parte o pedido de",
                "demonstração, condenando a ré ao pagamento de R$ 1.000,00,",
                "valor meramente ilustrativo. Dispositivo inventado.",
            ],
            740,
        )
        _assinatura(c, "JUÍZO FICTÍCIO - 10/06/2024 17:00:00")
        _rodape(c, "88001006", 1)

    _desenhar_sentenca()
    c.showPage()
    # Duplicata exata de conteúdo e da numeração (Pág. 1 de novo)
    _desenhar_sentenca()
    c.showPage()

    # Acórdão — 88001007
    y = _titulo(c, "ACÓRDÃO")
    y = _paragrafos(
        c,
        [
            "Acórdão fictício. Nega-se provimento ao recurso igualmente fictício.",
            "Votação unânime, apenas para o exemplo.",
        ],
        y,
    )
    _assinatura(c, "RELATOR FICTÍCIO - 01/09/2024 14:00:00")
    _rodape(c, "88001007", 1)
    c.showPage()

    # Intimação — 88001008
    y = _titulo(c, "INTIMAÇÃO")
    y = _paragrafos(
        c,
        [
            "Intimação fictícia às partes do teor do acórdão, para fins de teste.",
        ],
        y,
    )
    _assinatura(c, "SERVENTUÁRIO FICTÍCIO - 05/09/2024 09:30:00")
    _rodape(c, "88001008", 1)
    c.showPage()

    # Certidão — 88001009
    y = _titulo(c, "CERTIDÃO")
    y = _paragrafos(
        c,
        [
            "Certidão fictícia de trânsito em julgado, lavrada só para o exemplo.",
            "Fim do processo integral fictício.",
        ],
        y,
    )
    _assinatura(c, "SERVENTUÁRIO FICTÍCIO - 01/10/2024 11:00:00")
    _rodape(c, "88001009", 1)
    c.showPage()

    c.save()
    return caminho
