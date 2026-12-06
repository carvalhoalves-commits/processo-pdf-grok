
from processo_pdf_grok.modelos import Pagina
from processo_pdf_grok.verificacao import verificar_paginas


def _pagina(n, texto, doc=None, pag=None, em_branco=False, ilegivel=False):
    return Pagina(
        pagina_pdf=n,
        texto=texto,
        texto_sem_rodape=texto,
        id_documento=doc,
        pagina_documento=pag,
        caracteres_uteis=len(texto.replace(" ", "")),
        em_branco=em_branco,
        ilegivel=ilegivel,
    )


def test_lacuna_duplicata_ordem_e_conteudo():
    paginas = [
        _pagina(1, "contestação parte 1", "88001002", 1),
        _pagina(2, "contestação parte 2", "88001002", 2),
        _pagina(3, "contestação parte 4", "88001002", 4),  # falta p. 3
        _pagina(4, "sentença fictícia completa", "88001006", 1),
        _pagina(5, "sentença fictícia completa", "88001006", 1),  # duplicata
        _pagina(6, "página A depois da B", "88001010", 2),
        _pagina(7, "página B deveria ser a primeira", "88001010", 1),
        _pagina(8, "", None, None, em_branco=True),
    ]
    tipos = {a.tipo for a in verificar_paginas(paginas)}
    assert "lacuna" in tipos
    assert "duplicata_numeracao" in tipos
    assert "conteudo_duplicado" in tipos
    assert "fora_de_ordem" in tipos
    assert "em_branco" in tipos
    assert "sem_id" in tipos


def test_amostra_detecta_problemas_propositalmente(paginas_amostra):
    from processo_pdf_grok.verificacao import verificar_paginas

    achados = verificar_paginas(paginas_amostra)
    tipos = {a.tipo for a in achados}
    assert "lacuna" in tipos
    assert "conteudo_duplicado" in tipos
    assert "em_branco" in tipos
    assert "sem_id" in tipos
    lacuna = next(a for a in achados if a.tipo == "lacuna")
    assert lacuna.id_documento == "88001002"
    assert 3 in lacuna.paginas_documento
