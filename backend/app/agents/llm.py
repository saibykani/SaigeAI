"""LLM provider abstraction.

Saige works fully without an LLM. When GEMINI_API_KEY is set, Google Gemini is used for optional enrichment
(else Claude when ANTHROPIC_API_KEY is set). Every LLM output is treated as untrusted and verified before it is used.
"""

import logging
from typing import Protocol, TypeVar

import anthropic
from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMProvider(Protocol):
    name: str

    async def extract(self, *, system: str, prompt: str, schema: type[T]) -> T | None: ...


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str) -> None:
        self.client = anthropic.AsyncAnthropic(api_key=api_key, max_retries=2, timeout=90.0)
        self.model = model
        self.last_error: str | None = None

    async def extract(self, *, system: str, prompt: str, schema: type[T]) -> T | None:
        """Structured extraction. Returns None on any failure so callers fall back to the
        deterministic result - enrichment must never block the core workflow."""
        try:
            response = await self.client.messages.parse(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config={"effort": "low"},  # simple extraction; keep cost and latency low
                output_format=schema,
            )
        except anthropic.RateLimitError:
            logger.warning("LLM rate limited; using deterministic analysis")
            return None
        except anthropic.APIStatusError as exc:
            logger.warning("LLM request failed with status %s", exc.status_code)
            return None
        except anthropic.APIConnectionError:
            logger.warning("LLM unreachable; using deterministic analysis")
            return None
        except Exception as exc:  # noqa: BLE001 - enrichment must never break the core workflow
            logger.warning("LLM extraction failed: %s %s", type(exc).__name__, str(exc)[:200])
            return None
        if response.stop_reason in {"refusal", "max_tokens"}:
            logger.warning("LLM stopped with %s; using deterministic analysis", response.stop_reason)
            return None
        return response.parsed_output

    async def chat(self, *, system: str, messages: list[dict]) -> str | None:
        """Plain conversational reply (the Saige assistant). None on any failure."""
        try:
            # Vercel stops the function at 60 s and the web proxy earlier: answer within ~25 s or explain why not.
            response = await self.client.with_options(timeout=25.0, max_retries=0).messages.create(
                model=self.model, max_tokens=4000, system=system, messages=messages,
                output_config={"effort": "low"},  # quick, conversational answers
            )
        except Exception as exc:  # noqa: BLE001 - never break the chat; record why and fall back
            status = getattr(exc, "status_code", None)
            detail = str(getattr(exc, "message", "") or exc)[:300]
            self.last_error = f"{type(exc).__name__} {status or ''} {detail}".strip()
            logger.warning("Assistant LLM call failed: %s", self.last_error)
            return None
        if response.stop_reason == "refusal":
            self.last_error = "refusal"
            return None
        text = "".join(getattr(b, "text", "") for b in response.content if getattr(b, "type", "") == "text").strip()
        if not text:
            self.last_error = f"empty reply (stop_reason={response.stop_reason})"
        return text or None


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _text_of(content) -> str:
    """Message content is a string or a list of Anthropic-style blocks; Gemini needs plain text parts."""
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


class GeminiProvider:
    """Google Gemini (Gemini API, generateContent). Same contract as AnthropicProvider: None on any failure."""

    name = "gemini"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self.last_error: str | None = None

    async def _generate(self, payload: dict, timeout: float) -> str | None:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=timeout) as http:
                r = await http.post(GEMINI_URL.format(model=self.model), json=payload,
                                    headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"})
            if r.status_code != 200:
                detail = ""
                try:
                    detail = r.json().get("error", {}).get("message", "")
                except ValueError:
                    detail = r.text[:200]
                self.last_error = f"GeminiError {r.status_code} {detail[:300]}".strip()
                logger.warning("Gemini call failed: %s", self.last_error)
                return None
            data = r.json()
        except Exception as exc:  # noqa: BLE001 - AI must never break the core workflow
            self.last_error = f"{type(exc).__name__} {str(exc)[:300]}"
            logger.warning("Gemini call failed: %s", self.last_error)
            return None
        cands = data.get("candidates") or []
        if not cands:
            self.last_error = f"no answer ({(data.get('promptFeedback') or {}).get('blockReason') or 'empty'})"
            return None
        parts = (cands[0].get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        if not text:
            self.last_error = f"empty reply (finishReason={cands[0].get('finishReason')})"
        return text or None

    async def extract(self, *, system: str, prompt: str, schema: type[T]) -> T | None:
        """Structured extraction with Gemini's JSON-schema output. None on failure so callers use the deterministic result."""
        text = await self._generate({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema.model_json_schema(),
                                 "maxOutputTokens": 16000},
        }, timeout=45.0)
        if not text:
            return None
        try:
            return schema.model_validate_json(text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gemini output didn't match the schema: %s", str(exc)[:200])
            return None

    async def chat(self, *, system: str, messages: list[dict]) -> str | None:
        """Conversational reply (the Saige assistant). Answers within ~25 s (Vercel stops functions at 60 s)."""
        contents = [{"role": "model" if m.get("role") == "assistant" else "user", "parts": [{"text": _text_of(m.get("content", ""))}]}
                    for m in messages if _text_of(m.get("content", "")).strip()]
        return await self._generate({"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
                                     "generationConfig": {"maxOutputTokens": 4000}}, timeout=25.0)


_provider: LLMProvider | None = None
_provider_set = False


def get_provider() -> LLMProvider | None:
    global _provider, _provider_set
    if not _provider_set:
        s = get_settings()
        if s.gemini_enabled:  # Gemini first when its key is set, then Claude, else deterministic only
            _provider = GeminiProvider(s.gemini_api_key, s.gemini_model)
        elif s.llm_enabled:
            _provider = AnthropicProvider(s.anthropic_api_key, s.llm_model)
        else:
            _provider = None
        _provider_set = True
    return _provider


def set_provider(provider: LLMProvider | None) -> None:
    """Override the provider (tests)."""
    global _provider, _provider_set
    _provider, _provider_set = provider, True
