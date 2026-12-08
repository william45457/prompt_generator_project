import os
os.environ["DB_PATH"] = "test_prompts.db"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""
import httpx
from fastapi.testclient import TestClient
from app.config import settings
from app.llm import LLMClient
from app.main import app

def test_flow():
    with TestClient(app) as c:
        h = c.get("/health").json()
        assert h["status"] == "ok" and h["mode"] == "offline"
        assert len(c.get("/api/patterns").json()) == 6
        r = c.post("/api/generate", json={"task": "Search the web and compare cloud vendors, then decide the best option",
                                          "tools": ["web_search"], "risk_level": "high"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["evaluation"]["score"] >= 85 and d["mode"] == "offline"
        assert "## Objective" in d["prompt"] and "Worked Example" in d["prompt"] and "`web_search`" in d["prompt"]
        assert c.get(f"/api/prompts/{d['id']}").status_code == 200
        assert len(c.get("/api/history").json()) >= 1
        r2 = c.post("/api/refine", json={"prompt": d["prompt"], "feedback": "Answer in Hindi"})
        assert "Hindi" in r2.json()["prompt"]
        assert c.post("/api/generate", json={"task": "do something big", "pattern": "bogus"}).status_code == 422
        assert c.post("/api/generate", json={"task": "x"}).status_code == 422

def test_gemini_client_request_and_parse(monkeypatch):
    captured = {}

    class FakeResp:
        status_code = 200
        def raise_for_status(self): pass
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "AI learns patterns from data."}]}}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured.update({"url": url, "headers": headers, "json": json})
        return FakeResp()

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(settings, "gemini_model", "gemini-flash-latest")
    monkeypatch.setattr(httpx, "post", fake_post)

    client = LLMClient()
    assert client.enabled and client.provider == "gemini"
    out = client.complete("Be concise", "Explain how AI works in a few words", max_tokens=128)
    assert out == "AI learns patterns from data."
    assert captured["url"] == "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"
    assert captured["headers"]["X-goog-api-key"] == "test-key"
    assert captured["json"]["contents"][0]["parts"][0]["text"] == "Explain how AI works in a few words"
    assert captured["json"]["systemInstruction"]["parts"][0]["text"] == "Be concise"

def test_each_pattern_produces_distinct_prompt():
    from app.patterns import PATTERNS
    task = "Evaluate cloud deployment options and deliver an architecture recommendation"
    with TestClient(app) as c:
        outputs = {}
        for pat in PATTERNS:
            r = c.post("/api/generate", json={"task": task, "pattern": pat, "tools": ["web_search"]})
            assert r.status_code == 200, r.text
            d = r.json()
            assert d["pattern"] == pat
            assert d["evaluation"]["score"] >= 85, f"{pat} scored {d['evaluation']}"
            outputs[pat] = d["prompt"]

    # Every pattern must produce distinct Role, Failure Handling, and Output Format sections
    def section(prompt: str, heading: str) -> str:
        after = prompt.split(heading, 1)[1]
        return after.split("\n## ", 1)[0].strip()

    assert len({section(p, "# Role") for p in outputs.values()}) == len(PATTERNS)
    assert len({section(p, "## Constraints") for p in outputs.values()}) == len(PATTERNS)
    assert len({section(p, "## Failure Handling") for p in outputs.values()}) == len(PATTERNS)
    assert len({section(p, "## Output Format") for p in outputs.values()}) == len(PATTERNS)

def test_gemini_fallback_on_503(monkeypatch):
    calls = []

    class Resp503:
        status_code = 503
        request = httpx.Request("POST", "https://example.com")

    class Resp200:
        status_code = 200
        def raise_for_status(self): pass
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "Fallback worked"}]}}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.append(url)
        return Resp503() if "gemini-flash-latest" in url else Resp200()

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(settings, "gemini_model", "gemini-flash-latest")
    monkeypatch.setattr(settings, "gemini_fallback_models", "gemini-3-flash-preview")
    monkeypatch.setattr(httpx, "post", fake_post)

    out = LLMClient().complete("sys", "usr")
    assert out == "Fallback worked"
    assert len(calls) == 2
    assert "gemini-flash-latest" in calls[0] and "gemini-3-flash-preview" in calls[1]
