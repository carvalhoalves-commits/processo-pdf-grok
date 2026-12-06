
from processo_pdf_grok.indice import montar_indice
from processo_pdf_grok.resumo import SCHEMA_ANALISE, resumo_mock, resumir_com_grok
from processo_pdf_grok.verificacao import verificar_paginas


def test_schema_tem_campos_obrigatorios():
    assert SCHEMA_ANALISE["type"] == "object"
    for campo in ("resumo", "pontos", "indice", "avisos"):
        assert campo in SCHEMA_ANALISE["required"]
        assert campo in SCHEMA_ANALISE["properties"]
    assert SCHEMA_ANALISE["additionalProperties"] is False


def test_resumo_mock_cita_id_e_pagina(paginas_amostra):
    pecas = montar_indice(paginas_amostra)
    verificacao = verificar_paginas(paginas_amostra)
    dados = resumo_mock(paginas_amostra, pecas, verificacao)
    assert "ID 88001001" in dados["resumo"] or "Num. 88001001" in dados["resumo"]
    assert dados["indice"]
    assert dados["pontos"]
    assert any("88001001" in (p.get("citacao") or "") for p in dados["pontos"])
    assert any("lacuna" in a.lower() or "Pág. 3" in a or "p. 3" in a for a in dados["avisos"])
    assert any("advogado sempre confere" in a.lower() for a in dados["avisos"])


class _ClienteFake:
    def __init__(self):
        self.mensagens = None
        self.schema = None
        self.nome = None

    def completar_json(self, mensagens, *, schema, nome_schema="resposta", model=None):
        self.mensagens = mensagens
        self.schema = schema
        self.nome = nome_schema
        self.model = model
        return {
            "resumo": "Resumo fictício (ID 88001001, p. 1, PDF p. 3).",
            "pontos": [
                {
                    "texto": "Petição inicial fictícia.",
                    "id_documento": "88001001",
                    "pagina_documento": 1,
                    "pagina_pdf": 3,
                    "citacao": "ID 88001001, p. 1, PDF p. 3",
                }
            ],
            "indice": [],
            "avisos": [],
        }


def test_resumir_com_grok_usa_schema(paginas_amostra):
    pecas = montar_indice(paginas_amostra)
    cliente = _ClienteFake()
    dados = resumir_com_grok(paginas_amostra, pecas, [], cliente)
    assert cliente.nome == "analise_processo"
    assert cliente.schema is SCHEMA_ANALISE
    assert "ID 88001001" in (cliente.mensagens[1]["content"])
    assert dados["pontos"][0]["citacao"].startswith("ID 88001001")
