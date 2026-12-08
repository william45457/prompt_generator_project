import json, re
import httpx
from .config import settings

class LLMClient:
    """Thin wrapper over Gemini / Anthropic. If no API key, `enabled` is False and callers use offline logic."""

    def __init__(self):
        self._client = None
        self.provider = None
        if settings.gemini_api_key:
            self.provider = "gemini"
        elif settings.api_key:
            from anthropic import Anthropic
            self.provider = "anthropic"
            self._client = Anthropic(api_key=settings.api_key)
        self.enabled = self.provider is not None

    def _gemini_models(self) -> list[str]:
        models = [settings.gemini_model.strip()]
        for m in (settings.gemini_fallback_models or "").split(","):
            m = m.strip()
            if m and m not in models:
                models.append(m)
        return [m for m in models if m]

    def _complete_gemini(self, system: str, user: str, max_tokens: int) -> str:
        headers = {
            "Content-Type": "application/json",
            "X-goog-api-key": settings.gemini_api_key,
        }
        payload = {
            "contents": [{"parts": [{"text": user}]}],
            "generationConfig": {"maxOutputTokens": max_tokens},
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}

        last_err = None
        for model in self._gemini_models():
            url = f"{settings.gemini_base_url.rstrip('/')}/models/{model}:generateContent"
            try:
                resp = httpx.post(url, headers=headers, json=payload, timeout=15.0)
                if resp.status_code in (404, 429, 503):
                    last_err = httpx.HTTPStatusError(
                        f"{resp.status_code} for model {model}", request=resp.request, response=resp
                    )
                    continue
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    raise ValueError("Gemini response contained no candidates")
                parts = (candidates[0].get("content") or {}).get("parts") or []
                text_parts = [
                    p.get("text", "")
                    for p in parts
                    if isinstance(p, dict) and not p.get("thought")
                ]
                if not any(text_parts):
                    text_parts = [p.get("text", "") for p in parts if isinstance(p, dict)]
                text = "".join(text_parts).strip()
                if not text:
                    raise ValueError("Gemini response contained empty text")
                return text
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = exc
                continue
        if last_err is not None:
            raise last_err
        raise RuntimeError("No Gemini model configured")

    def complete(self, system: str, user: str, max_tokens: int = 2500) -> str:
        if self.provider == "gemini":
            return self._complete_gemini(system, user, max_tokens)
        if self.provider == "anthropic":
            resp = self._client.messages.create(
                model=settings.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
        raise RuntimeError("No LLM provider configured")

    @staticmethod
    def parse_json(text: str):
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        return json.loads(text)
