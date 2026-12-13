"""Gemini provider: request shape, parsing, structured output, failure handling and provider choice."""

import httpx
from pydantic import BaseModel

from app.agents import llm


class Skills(BaseModel):
    skills: list[str]


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data, self.text = status, data, str(data)

    def json(self):
        return self._data


def _patch(monkeypatch, status, data, seen):
    async def fake_post(self, url, json=None, headers=None):
        seen.append({"url": url, "json": json, "headers": headers})
        return FakeResp(status, data)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)


def _answer(text):
    return {"candidates": [{"content": {"parts": [{"text": "thinking...", "thought": True}, {"text": text}]}, "finishReason": "STOP"}]}


async def test_chat_maps_roles_and_skips_thoughts(monkeypatch):
    seen: list = []
    _patch(monkeypatch, 200, _answer("Hello Asha"), seen)
    p = llm.GeminiProvider("AIzaTEST", "gemini-2.5-flash")
    out = await p.chat(system="be brief", messages=[{"role": "user", "content": "hi"}, {"role": "assistant", "content": "yo"},
                                                    {"role": "user", "content": [{"type": "text", "text": "again"}]}])
    assert out == "Hello Asha"
    req = seen[0]
    assert "gemini-2.5-flash:generateContent" in req["url"] and req["headers"]["x-goog-api-key"] == "AIzaTEST"
    assert [c["role"] for c in req["json"]["contents"]] == ["user", "model", "user"]
    assert req["json"]["contents"][2]["parts"][0]["text"] == "again"
    assert req["json"]["systemInstruction"]["parts"][0]["text"] == "be brief"


async def test_extract_uses_json_schema_and_validates(monkeypatch):
    seen: list = []
    _patch(monkeypatch, 200, _answer('{"skills": ["Java", "Selenium"]}'), seen)
    p = llm.GeminiProvider("AIzaTEST", "gemini-2.5-flash")
    out = await p.extract(system="s", prompt="p", schema=Skills)
    assert out == Skills(skills=["Java", "Selenium"])
    cfg = seen[0]["json"]["generationConfig"]
    assert cfg["responseMimeType"] == "application/json" and "skills" in cfg["responseJsonSchema"]["properties"]
    _patch(monkeypatch, 200, _answer("not json"), seen)
    assert await p.extract(system="s", prompt="p", schema=Skills) is None


async def test_errors_return_none_and_explain(monkeypatch):
    _patch(monkeypatch, 429, {"error": {"message": "Resource has been exhausted"}}, [])
    p = llm.GeminiProvider("AIzaTEST", "gemini-2.5-flash")
    assert await p.chat(system="s", messages=[{"role": "user", "content": "hi"}]) is None
    assert "429" in p.last_error and "exhausted" in p.last_error


def test_gemini_is_preferred_when_its_key_is_set(monkeypatch):
    from app.config import get_settings

    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", "AIzaREAL")
    llm._provider_set = False
    try:
        assert isinstance(llm.get_provider(), llm.GeminiProvider)
        monkeypatch.setattr(s, "gemini_api_key", "placeholder")
        llm._provider_set = False
        assert llm.get_provider() is None  # no Claude key in tests either: deterministic only
    finally:
        llm.set_provider(None)
