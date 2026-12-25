"""Groq through its OpenAI-compatible Chat Completions endpoint.

Groq serves open-weight models on its own hardware. Its JSON mode is
`response_format: json_object`, the same as DeepSeek's, so the orchestrator's prompt
describes the JSON shape and the validator checks it. Groq reports no cached-token
count, so cached input tokens are always 0.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.modules.ai.providers.base import (
    GenerateRequest,
    GenerateResult,
    ModelInfo,
    Usage,
    http_client,
    merge_turns,
    send,
)
from app.modules.ai.providers.deepseek import parse_response as _parse_chat_completion


class GroqProvider:
    key = "groq"

    def __init__(self, api_key: str):
        self._api_key = api_key

    def _client(self) -> httpx.AsyncClient:
        return http_client(
            get_settings().groq_base_url.rstrip("/"), {"Authorization": f"Bearer {self._api_key}"}
        )

    async def generate(self, request: GenerateRequest) -> GenerateResult:
        messages: list[dict[str, str]] = [{"role": "system", "content": request.system}]
        messages += [{"role": t.role, "content": t.text} for t in merge_turns(request.turns)]
        body: dict[str, Any] = {
            "model": request.model,
            "messages": messages,
            "max_completion_tokens": request.max_output_tokens,
            "stream": False,
        }
        if request.temperature is not None:
            body["temperature"] = request.temperature
        if request.response_schema is not None:
            body["response_format"] = {"type": "json_object"}
        async with self._client() as client:
            data = await send(client, "POST", "/chat/completions", json=body)
        return parse_response(data, request.model)

    async def list_models(self) -> list[ModelInfo]:
        async with self._client() as client:
            data = await send(client, "GET", "/models")
        return [ModelInfo(model_id=str(m["id"])) for m in data.get("data") or [] if m.get("id")]


def parse_response(data: dict[str, Any], model: str) -> GenerateResult:
    result = _parse_chat_completion(data, model)
    # Groq does not report cache hits; make that explicit rather than trusting a shared field.
    result.usage = Usage(
        input_tokens=result.usage.input_tokens,
        output_tokens=result.usage.output_tokens,
        cached_input_tokens=0,
    )
    return result
