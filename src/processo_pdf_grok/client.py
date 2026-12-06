
"""Cliente da API do Grok (xAI) com saídas estruturadas (JSON Schema).

A chamada vai para ``POST https://api.x.ai/v1/chat/completions``. A chave
vem só da variável de ambiente ``XAI_API_KEY`` (ou do parâmetro
``api_key``) e nunca é gravada no código. O modelo padrão é ``grok-4.7``,
trocável por ``XAI_MODEL``. Erros não repetem a chave.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Callable
from urllib.parse import urljoin

DEFAULT_MODEL = "grok-4.7"
DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_TIMEOUT = 90.0
DEFAULT_RETRIES = 3
ENV_API_KEY = "XAI_API_KEY"
ENV_MODEL = "XAI_MODEL"
ENV_BASE_URL = "XAI_API_BASE"

RETRIAVEIS = {429, 500, 502, 503, 504}


class GrokError(Exception):
    """Erro genérico na comunicação com a API do Grok."""


class GrokConfigError(GrokError):
    """Configuração ausente ou inválida (por exemplo, falta a chave)."""


class GrokTimeoutError(GrokError):
    """A requisição excedeu o tempo limite."""


class GrokAPIError(GrokError):
    """A API recusou a requisição ou devolveu uma resposta inválida."""

    def __init__(self, mensagem: str, *, status: int | None = None) -> None:
        super().__init__(mensagem)
        self.status = status


def _redigir(texto: str, segredo: str | None) -> str:
    if not segredo:
        return texto
    return texto.replace(segredo, "[REDACTED]")


def _ler_conteudo_chat(carga: dict[str, Any]) -> str:
    escolhas = carga.get("choices") or []
    if not escolhas:
        raise GrokAPIError("A API não devolveu nenhuma escolha de resposta.")
    mensagem = escolhas[0].get("message") or {}
    conteudo = mensagem.get("content")
    if isinstance(conteudo, list):
        partes = []
        for item in conteudo:
            if isinstance(item, dict) and item.get("type") in {"text", "output_text"}:
                partes.append(item.get("text") or "")
            elif isinstance(item, str):
                partes.append(item)
        conteudo = "".join(partes)
    if not isinstance(conteudo, str) or not conteudo.strip():
        raise GrokAPIError("A API devolveu uma resposta sem conteúdo textual.")
    return conteudo


def analisar_json(texto: str) -> dict[str, Any]:
    """Interpreta o JSON devolvido pelo modelo (objeto ou cerca markdown)."""
    bruto = texto.strip()
    if bruto.startswith("```"):
        linhas = bruto.splitlines()
        if linhas and linhas[0].startswith("```"):
            linhas = linhas[1:]
        if linhas and linhas[-1].strip() == "```":
            linhas = linhas[:-1]
        bruto = "\n".join(linhas).strip()
    try:
        dados = json.loads(bruto)
    except json.JSONDecodeError as exc:
        raise GrokAPIError(f"A API devolveu um JSON inválido: {exc}.") from exc
    if not isinstance(dados, dict):
        raise GrokAPIError("A API devolveu um JSON que não é um objeto.")
    return dados


def formato_json_schema(nome: str, schema: dict[str, Any]) -> dict[str, Any]:
    """Monta o ``response_format`` de saídas estruturadas da API da xAI."""
    return {
        "type": "json_schema",
        "json_schema": {
            "name": nome,
            "strict": True,
            "schema": schema,
        },
    }


class HttpGrokClient:
    """Cliente HTTP da API Chat Completions da xAI, com tentativas e tempo limite."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        opener: Callable[[urllib.request.Request, float], Any] | None = None,
        pausa: Callable[[float], None] | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get(ENV_API_KEY, "")
        self.base_url = (
            (base_url or os.environ.get(ENV_BASE_URL) or DEFAULT_BASE_URL).rstrip("/")
            + "/"
        )
        self.model = model or os.environ.get(ENV_MODEL) or DEFAULT_MODEL
        self.timeout = float(timeout)
        self.retries = max(1, int(retries))
        self._opener = opener
        self._pausa = pausa or time.sleep
        if not self.api_key:
            raise GrokConfigError(
                "Informe a chave da API do Grok pela variável de ambiente "
                "XAI_API_KEY ou pelo parâmetro api_key."
            )

    def completar(
        self,
        mensagens: list[dict[str, str]],
        *,
        model: str | None = None,
        response_format: dict[str, Any] | None = None,
        temperature: float = 0,
    ) -> str:
        corpo: dict[str, Any] = {
            "model": model or self.model,
            "messages": mensagens,
            "temperature": temperature,
        }
        if response_format is not None:
            corpo["response_format"] = response_format
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        url = urljoin(self.base_url, "chat/completions")
        ultimo_erro: Exception | None = None
        for tentativa in range(1, self.retries + 1):
            requisicao = urllib.request.Request(
                url,
                data=dados,
                method="POST",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            try:
                if self._opener is not None:
                    resposta = self._opener(requisicao, self.timeout)
                    contexto = resposta if hasattr(resposta, "__enter__") else None
                else:
                    contexto = urllib.request.urlopen(requisicao, timeout=self.timeout)
                    resposta = contexto
                try:
                    bruto = resposta.read()
                    status = getattr(resposta, "status", None) or getattr(
                        resposta, "code", 200
                    )
                finally:
                    if contexto is not None:
                        contexto.close()
                    elif hasattr(resposta, "close"):
                        resposta.close()
            except urllib.error.HTTPError as exc:
                corpo_erro = ""
                try:
                    corpo_erro = exc.read().decode("utf-8", errors="replace")
                except Exception:
                    corpo_erro = ""
                mensagem = _redigir(
                    f"A API devolveu HTTP {exc.code}: {corpo_erro or exc.reason}",
                    self.api_key,
                )
                if exc.code in RETRIAVEIS and tentativa < self.retries:
                    ultimo_erro = GrokAPIError(mensagem, status=exc.code)
                    self._pausa(min(8.0, 2 ** tentativa))
                    continue
                raise GrokAPIError(mensagem, status=exc.code) from exc
            except urllib.error.URLError as exc:
                motivo = _redigir(str(exc.reason or exc), self.api_key)
                if tentativa < self.retries:
                    ultimo_erro = GrokTimeoutError(
                        f"Falha de rede ao chamar a API do Grok: {motivo}"
                    )
                    self._pausa(min(8.0, 2 ** tentativa))
                    continue
                raise GrokTimeoutError(
                    f"Falha de rede ao chamar a API do Grok: {motivo}"
                ) from exc
            except TimeoutError as exc:
                if tentativa < self.retries:
                    ultimo_erro = GrokTimeoutError(
                        "A requisição à API do Grok excedeu o tempo limite."
                    )
                    self._pausa(min(8.0, 2 ** tentativa))
                    continue
                raise GrokTimeoutError(
                    "A requisição à API do Grok excedeu o tempo limite."
                ) from exc

            try:
                carga = json.loads(bruto.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise GrokAPIError("A API devolveu um corpo que não é JSON.") from exc
            if not isinstance(carga, dict):
                raise GrokAPIError("A API devolveu um JSON inesperado.")
            if status and int(status) >= 400:
                mensagem = _redigir(
                    f"A API devolveu HTTP {status}: {carga}",
                    self.api_key,
                )
                raise GrokAPIError(mensagem, status=int(status))
            return _ler_conteudo_chat(carga)

        assert ultimo_erro is not None
        raise ultimo_erro

    def completar_json(
        self,
        mensagens: list[dict[str, str]],
        *,
        schema: dict[str, Any],
        nome_schema: str = "resposta",
        model: str | None = None,
    ) -> dict[str, Any]:
        """Chama a API com ``response_format`` json_schema e devolve o objeto."""
        texto = self.completar(
            mensagens,
            model=model,
            response_format=formato_json_schema(nome_schema, schema),
        )
        return analisar_json(texto)
