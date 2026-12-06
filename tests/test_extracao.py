
def test_extrai_ids_e_paginas_da_amostra(paginas_amostra):
    assert len(paginas_amostra) == 18
    capa = paginas_amostra[0]
    assert capa.pagina_pdf == 1
    assert capa.id_documento is None

    inicial = paginas_amostra[2]
    assert inicial.id_documento == "88001001"
    assert inicial.pagina_documento == 1
    assert inicial.assinado and "USUÁRIO FICTÍCIO" in inicial.assinado

    # Página em branco proposital (PDF p. 9)
    branca = paginas_amostra[8]
    assert branca.em_branco

    # Sentença e sua cópia
    sent1, sent2 = paginas_amostra[13], paginas_amostra[14]
    assert sent1.id_documento == sent2.id_documento == "88001006"
    assert "SENTENÇA" in (sent1.texto_sem_rodape or sent1.texto).upper()
