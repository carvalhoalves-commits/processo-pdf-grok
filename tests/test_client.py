
from __future__ import annotations

import io
import json
import urllib.error

import pytest

from processo_pdf_grok.client import (
    GrokAPIError,
    GrokConfigError,
    HttpGrokClient,
    analisar_json,
    formato_json_schema,
)
from processo_pdf_grok.resumo import SCHEMA_ANALISE


class _Resp:
    def __init__(self, payload, status=200):
        self.status = status
        self.code = status
        self._payload = payload

    def read(self):
        if isinstance(self._payload, bytes):
            return self._payload
        return json.dumps(self._payload).encode("utf-8")

    def close(self):
        return None


def test_exige_chave(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    with pytest.raises(GrokConfigError):
        HttpGrokClient(api_key="")


def test_completar_json_envia_schema_e_modelo(monkeypatch):
    visto = {}

    def opener(req, timeout):
        visto["url"] = req.full_url
        visto["timeout"] = timeout
        visto["auth"] = req.get_header("Authorization")
        visto["corpo"] = json.loads(req.data.decode("utf-8"))
        conteudo = json.dumps(
            {"resumo": "ok", "pontos": [], "indice": [], "avisos": []}
        )
        return _Resp(
            {
                "choices": [
                    {"message": {"content": conteudo}},
                ]
            }
        )

    cliente = HttpGrokClient(
        api_key="chave-secreta-teste",
        model="grok-4.7",
        opener=opener,
        retries=1,
    )
    dados = cliente.completar_json(
        [{"role": "user", "content": "oi"}],
        schema=SCHEMA_ANALISE,
        nome_schema="analise_processo",
    )
    assert dados["resumo"] == "ok"
    assert visto["url"].endswith("/chat/completions")
    assert visto["auth"] == "Bearer chave-secreta-teste"
    corpo = visto["corpo"]
    assert corpo["model"] == "grok-4.7"
    assert corpo["response_format"] == formato_json_schema(
        "analise_processo", SCHEMA_ANALISE
    )
    assert corpo["response_format"]["type"] == "json_schema"
    assert corpo["response_format"]["json_schema"]["strict"] is True


def test_erro_http_redige_a_chave():
    def opener(req, timeout):
        raise urllib.error.HTTPError(
            req.full_url,
            401,
            "Unauthorized",
            hdrs=None,
            fp=io.BytesIO(b"invalid chave-secreta-teste"),
        )

    cliente = HttpGrokClient(
        api_key="chave-secreta-teste", opener=opener, retries=1
    )
    with pytest.raises(GrokAPIError) as exc:
        cliente.completar([{"role": "user", "content": "oi"}])
    assert exc.value.status == 401
    assert "chave-secreta-teste" not in str(exc.value)
    assert "[REDACTED]" in str(exc.value)


def test_retry_em_429_depois_sucesso():
    chamadas = {"n": 0}

    def opener(req, timeout):
        chamadas["n"] += 1
        if chamadas["n"] == 1:
            raise urllib.error.HTTPError(
                req.full_url, 429, "Too Many Requests", hdrs=None, fp=io.BytesIO(b"")
            )
        return _Resp(
            {"choices": [{"message": {"content": "ok"}}]}
        )

    cliente = HttpGrokClient(
        api_key="k", opener=opener, retries=3, pausa=lambda _s: None
    )
    assert cliente.completar([{"role": "user", "content": "oi"}]) == "ok"
    assert chamadas["n"] == 2


def test_analisar_json_com_cerca():
    dados = analisar_json("```json\n{\"a\": 1}\n```")
    assert dados == {"a": 1}
