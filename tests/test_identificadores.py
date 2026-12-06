
from processo_pdf_grok.identificadores import extrair_identificadores, remover_rodape
from processo_pdf_grok.modelos import formatar_citacao


def test_num_pag_do_pje():
    texto = "Conteúdo da peça\nNum. 88001001 - Pág. 2\n"
    ids = extrair_identificadores(texto)
    assert ids.id_documento == "88001001"
    assert ids.pagina_documento == 2


def test_documento_id_e_fls_e_pagina_de():
    texto = (
        "Documento id 88001999 - Volume (0000000-00.2024.8.05.0000_VOL_001)\n"
        "fls. 123\nPágina 3 de 10\n"
    )
    ids = extrair_identificadores(texto)
    assert ids.id_documento == "88001999"
    assert ids.folha == 123
    assert ids.pagina_de == (3, 10)


def test_assinatura_e_rodape_removido():
    texto = (
        "Pedido de intimação\n"
        "Assinado eletronicamente por: USUÁRIO FICTÍCIO - 15/03/2024 10:00:00\n"
        "Num. 88001008 - Pág. 1\n"
    )
    ids = extrair_identificadores(texto)
    assert ids.assinado.startswith("USUÁRIO FICTÍCIO")
    util = remover_rodape(texto)
    assert "Num. 88001008" not in util
    assert "Assinado eletronicamente" not in util
    assert "Pedido de intimação" in util


def test_citacao_com_e_sem_id():
    assert formatar_citacao("88001001", 2, 6) == "ID 88001001, p. 2, PDF p. 6"
    assert formatar_citacao(None, None, 2) == "PDF p. 2"


def test_rodape_truncado_ainda_le_o_id():
    ids = extrair_identificadores("Peça\nNum. 88001222 - Pá\n")
    assert ids.id_documento == "88001222"
    assert ids.pagina_documento is None


def test_variantes_de_paginacao_e_rotulo_pje():
    from processo_pdf_grok.identificadores import fundir_identificadores

    ids = extrair_identificadores(
        "Despacho de mero expediente\n"
        "Documento id 88001888 - Despacho\n"
        "Pág.: 3 de 10\n"
    )
    assert ids.id_documento == "88001888"
    assert ids.rotulo_pje == "Despacho"
    assert ids.pagina_de == (3, 10)
    assert ids.pagina_documento == 3

    ids2 = extrair_identificadores("Pág. 2/5\nNúmero do documento: 88001777\n")
    assert ids2.id_documento == "88001777"
    assert ids2.pagina_de == (2, 5)

    ids3 = extrair_identificadores(
        "Documento id 88001666 - Volume (0000000-00.2024.8.05.0000_VOL_001)\n"
    )
    assert ids3.id_documento == "88001666"
    assert ids3.rotulo_pje is None  # Volume não é tipo de peça

    fundido = fundir_identificadores(ids2, ids)
    assert fundido.id_documento == "88001777"
    assert fundido.rotulo_pje == "Despacho"
