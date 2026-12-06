
from processo_pdf_grok.indice import aplicar_indice_grok, classificar_texto, montar_indice
from processo_pdf_grok.modelos import Pagina, Peca


def test_indice_da_amostra(paginas_amostra):
    pecas = montar_indice(paginas_amostra)
    tipos = [p.tipo for p in pecas]
    assert "petição inicial" in tipos
    assert "contestação" in tipos
    assert "réplica" in tipos
    assert "procuração" in tipos
    assert "decisão" in tipos
    assert "sentença" in tipos
    assert "acórdão" in tipos
    assert "intimação" in tipos
    assert "certidão" in tipos

    inicial = next(p for p in pecas if p.tipo == "petição inicial")
    assert inicial.id_documento == "88001001"
    assert inicial.pagina_pdf_inicio == 3
    assert "ID 88001001" in inicial.citacao()
    assert "PDF pp." in inicial.citacao()
    assert inicial.confianca >= 0.85

    contest = next(p for p in pecas if p.tipo == "contestação")
    assert contest.id_documento == "88001002"

    # A página em branco não deve ser chutada como alguma peça conhecida.
    branca = next(p for p in pecas if p.id_documento == "88001000")
    assert branca.tipo == "indeterminado"


def test_rotulo_pje_do_rodape_tem_alta_confianca():
    tipo, titulo, conf = classificar_texto(
        "Encaminhe-se ao arquivo.\n",
        rotulo_pje="Despacho",
    )
    assert tipo == "despacho"
    assert conf >= 0.9
    assert "Despacho" in titulo


def test_titulo_replica_nao_vira_contestacao():
    tipo, _, conf = classificar_texto(
        "RÉPLICA\nO autor apresenta réplica à contestação, em caráter demonstrativo.\n"
    )
    assert tipo == "réplica"
    assert conf >= 0.85


def test_nao_chuta_quando_o_texto_e_ambiguo():
    tipo, _, conf = classificar_texto(
        "O feito tramita com sentença, acórdão e contestação mencionados "
        "apenas em relatório genérico, sem título de peça."
    )
    assert tipo == "indeterminado"


def test_tipos_novos_por_titulo():
    for titulo, esperado in [
        ("EMBARGOS DE DECLARAÇÃO", "embargos de declaração"),
        ("CONTRARRAZÕES", "contrarrazões"),
        ("ATA DE AUDIÊNCIA", "ata de audiência"),
        ("LAUDO PERICIAL", "laudo"),
        ("RECURSO DE APELAÇÃO", "recurso"),
    ]:
        tipo, _, conf = classificar_texto(titulo + "\nPeça fictícia de teste.\n")
        assert tipo == esperado, (titulo, tipo)
        assert conf >= 0.85


def test_grok_so_refina_indeterminado():
    pecas = [
        Peca(
            tipo="indeterminado",
            titulo="Peça",
            id_documento="88001011",
            pagina_pdf_inicio=2,
            pagina_pdf_fim=2,
            confianca=0.2,
        ),
        Peca(
            tipo="sentença",
            titulo="SENTENÇA",
            id_documento="88001012",
            pagina_pdf_inicio=3,
            pagina_pdf_fim=3,
            confianca=0.95,
        ),
    ]
    carga = {
        "indice": [
            {
                "tipo": "ofício",
                "id_documento": "88001011",
                "pagina_pdf_inicio": 2,
            },
            {
                "tipo": "despacho",
                "id_documento": "88001012",
                "pagina_pdf_inicio": 3,
            },
        ]
    }
    ajustes = aplicar_indice_grok(pecas, carga)
    assert ajustes[0].tipo == "ofício"
    assert ajustes[1].tipo == "sentença"  # confiança alta, não sobrescreve
