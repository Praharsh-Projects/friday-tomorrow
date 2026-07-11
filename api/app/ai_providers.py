from __future__ import annotations

import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Generic, Literal, Protocol, TypeVar, cast

import httpx
from pydantic import BaseModel, ValidationError

AIProviderMode = Literal["ollama", "google", "fallback"]
StructuredModel = TypeVar("StructuredModel", bound=BaseModel)


class AISettings(Protocol):
    ai_provider_order: str
    ai_timeout_seconds: float
    ollama_base_url: str
    ollama_model: str
    google_gemma_model: str

    @property
    def effective_google_gemma_api_key(self) -> str | None: ...


@dataclass(frozen=True)
class ProviderResult(Generic[StructuredModel]):
    value: StructuredModel
    mode: AIProviderMode
    latency_ms: int


@dataclass
class _CircuitState:
    failures: int = 0
    open_until: datetime | None = None


class AIProviderChain:
    """Small, synchronous provider chain suited to FastAPI's sync routes.

    Model output is never trusted merely because it is JSON. Every successful
    provider result is validated by the same Pydantic type used by the route.
    """

    def __init__(
        self,
        settings: AISettings,
        *,
        transport: httpx.BaseTransport | None = None,
        failure_threshold: int = 3,
        circuit_seconds: int = 60,
    ) -> None:
        self.settings = settings
        self.transport = transport
        self.failure_threshold = failure_threshold
        self.circuit_seconds = circuit_seconds
        self._circuits = {"ollama": _CircuitState(), "google": _CircuitState()}

    def generate(
        self,
        *,
        schema: type[StructuredModel],
        system_prompt: str,
        user_prompt: str,
        fallback: Callable[[], StructuredModel],
    ) -> ProviderResult[StructuredModel]:
        for provider in self._provider_order():
            if provider == "fallback":
                break
            if self._is_open(provider):
                continue
            started = time.monotonic()
            try:
                raw = (
                    self._ollama(schema, system_prompt, user_prompt)
                    if provider == "ollama"
                    else self._google(schema, system_prompt, user_prompt)
                )
                value = schema.model_validate_json(raw)
                self._record_success(provider)
                return ProviderResult(
                    value=value,
                    mode=cast(AIProviderMode, provider),
                    latency_ms=max(0, round((time.monotonic() - started) * 1000)),
                )
            except (httpx.HTTPError, LookupError, TypeError, ValueError, ValidationError):
                self._record_failure(provider)

        started = time.monotonic()
        return ProviderResult(
            value=fallback(),
            mode="fallback",
            latency_ms=max(0, round((time.monotonic() - started) * 1000)),
        )

    def _provider_order(self) -> list[AIProviderMode]:
        allowed: set[str] = {"ollama", "google", "fallback"}
        values = [
            value.strip().lower()
            for value in self.settings.ai_provider_order.split(",")
            if value.strip().lower() in allowed
        ]
        if "fallback" not in values:
            values.append("fallback")
        return cast(list[AIProviderMode], values)

    def _ollama(
        self,
        schema: type[StructuredModel],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        base_url = self.settings.ollama_base_url.rstrip("/")
        with httpx.Client(
            timeout=self.settings.ai_timeout_seconds,
            transport=self.transport,
        ) as client:
            response = client.post(
                f"{base_url}/api/chat",
                json={
                    "model": self.settings.ollama_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "stream": False,
                    "format": schema.model_json_schema(),
                    "options": {"temperature": 0},
                    "keep_alive": "30m",
                },
            )
            response.raise_for_status()
            content = response.json()["message"]["content"]
            if not isinstance(content, str):
                raise TypeError("Ollama returned non-text content")
            return content

    def _google(
        self,
        schema: type[StructuredModel],
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        key = self.settings.effective_google_gemma_api_key
        if not key:
            raise LookupError("Google Gemma is not configured")
        model = self.settings.google_gemma_model
        schema_text = schema.model_json_schema()
        with httpx.Client(
            timeout=self.settings.ai_timeout_seconds,
            transport=self.transport,
        ) as client:
            response = client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key},
                json={
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [
                        {
                            "role": "user",
                            "parts": [
                                {
                                    "text": (
                                        f"{user_prompt}\n\nReturn JSON only. It must conform to "
                                        f"this schema: {schema_text}"
                                    )
                                }
                            ],
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0,
                        "responseMimeType": "application/json",
                    },
                },
            )
            response.raise_for_status()
            payload: dict[str, Any] = response.json()
            content = payload["candidates"][0]["content"]["parts"][0]["text"]
            if not isinstance(content, str):
                raise TypeError("Google Gemma returned non-text content")
            return content

    def _is_open(self, provider: Literal["ollama", "google"]) -> bool:
        open_until = self._circuits[provider].open_until
        if open_until is None:
            return False
        if open_until <= datetime.now(UTC):
            self._circuits[provider] = _CircuitState()
            return False
        return True

    def _record_success(self, provider: Literal["ollama", "google"]) -> None:
        self._circuits[provider] = _CircuitState()

    def _record_failure(self, provider: Literal["ollama", "google"]) -> None:
        state = self._circuits[provider]
        state.failures += 1
        if state.failures >= self.failure_threshold:
            state.open_until = datetime.now(UTC) + timedelta(seconds=self.circuit_seconds)


_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b\d{6}[-+]\d{4}\b"), "[redacted-personnummer]"),
    (re.compile(r"\b(?:\d[ -]?){10,16}\b"), "[redacted-account]"),
    (
        re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
        "[redacted-email]",
    ),
    (re.compile(r"(?<!\d)(?:\+46|0)[1-9](?:[ -]?\d){6,9}(?!\d)"), "[redacted-phone]"),
)


def redact_sensitive_data(text: str) -> str:
    result = text
    for pattern, replacement in _SENSITIVE_PATTERNS:
        result = pattern.sub(replacement, result)
    return result
