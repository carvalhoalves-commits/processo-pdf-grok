
import json

from processo_pdf_grok.cli import main


def test_cli_texto_e_json_mock(amostra_pdf, capsys):
    codigo = main([str(amostra_pdf), "--mock"])
    assert codigo == 0
    saida = capsys.readouterr().out
    assert "ANÁLISE DE PROCESSO INTEGRAL EM PDF" in saida
    assert "ID 88001001" in saida or "Num. 88001001" in saida
    assert "VERIFICAÇÃO DE PÁGINAS" in saida
    assert "ÍNDICE DAS PEÇAS" in saida
    assert "Petição inicial" in saida or "petição inicial" in saida.lower()
    assert "O advogado sempre confere" in saida
    assert "LGPD" in saida

    codigo = main([str(amostra_pdf), "--json", "--mock"])
    assert codigo == 0
    dados = json.loads(capsys.readouterr().out)
    assert dados["total_paginas"] == 18
    assert dados["resumo"]["pontos"]
    tipos = {item["tipo"] for item in dados["verificacao"]}
    assert "lacuna" in tipos
    assert "conteudo_duplicado" in tipos


def test_cli_arquivo_ausente():
    assert main(["/tmp/nao-existe-processo-ficticio.pdf"]) == 2


def test_cli_gerar_amostra(tmp_path, capsys):
    destino = tmp_path / "exemplo.pdf"
    assert main(["--gerar-amostra", str(destino)]) == 0
    assert destino.is_file()
    assert "Amostra fictícia" in capsys.readouterr().out
