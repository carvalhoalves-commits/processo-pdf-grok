
from processo_pdf_grok.indice import montar_indice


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

    contest = next(p for p in pecas if p.tipo == "contestação")
    assert contest.id_documento == "88001002"
