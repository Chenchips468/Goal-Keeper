"""Optional multi-provider LLM client — standard library only (urllib, no SDKs).

Supports three providers, selected per request: Gemini (Google), Claude
(Anthropic), and GPT (OpenAI). A key may come from the request (entered in the
Settings UI) or, as a fallback, from the environment:

    GEMINI_API_KEY / GOOGLE_API_KEY     (gemini)
    ANTHROPIC_API_KEY                   (anthropic)
    OPENAI_API_KEY                      (openai)

When no key is available, or on any HTTP/parse error, the helpers return None so
the engine surfaces a "couldn't generate" message instead of inventing tasks.

The Anthropic call uses the raw Messages API (POST /v1/messages, x-api-key +
anthropic-version) rather than the SDK, to keep the project dependency-free —
matching the Gemini/OpenAI calls.
"""

import os
import sys
import json
import urllib.request
import urllib.error

TIMEOUT_SECONDS = 30

PROVIDERS = ("gemini", "anthropic", "openai")
PROVIDER_LABELS = {
    "gemini": "Gemini (Google)",
    "anthropic": "Claude (Anthropic)",
    "openai": "GPT (OpenAI)",
}
DEFAULT_PROVIDER = "gemini"
DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "anthropic": "claude-opus-4-8",
    "openai": "gpt-4o-mini",
}
_ENV_KEYS = {
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "openai": ("OPENAI_API_KEY",),
}
_ENV_MODELS = {"gemini": "GEMINI_MODEL", "anthropic": "ANTHROPIC_MODEL", "openai": "OPENAI_MODEL"}


def normalize_provider(provider):
    return provider if provider in PROVIDERS else DEFAULT_PROVIDER


def _env_key(provider):
    for name in _ENV_KEYS.get(provider, ()):
        if os.environ.get(name):
            return os.environ[name]
    return None


def _resolve_key(provider, api_key):
    return (api_key or "").strip() or _env_key(provider)


def default_model(provider=None):
    """Default model: env var (e.g. GEMINI_MODEL) > built-in default."""
    provider = normalize_provider(provider)
    return os.environ.get(_ENV_MODELS.get(provider, "")) or DEFAULT_MODELS.get(provider, "")


def is_enabled(provider=None, api_key=None):
    return bool(_resolve_key(normalize_provider(provider), api_key))


def _http(url, headers, body=None, method="POST"):
    """Issue a JSON request and return the parsed response. Raises on HTTP error."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
        return json.loads(resp.read())


def _call(provider, model, key, prompt, temperature=0.4, response_json=False):
    """Provider-specific generateContent / messages / chat call -> text."""
    if provider == "gemini":
        gen = {"temperature": temperature}
        if response_json:
            gen["responseMimeType"] = "application/json"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
            f":generateContent?key={key}"
        )
        payload = _http(url, {"Content-Type": "application/json"},
                        {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": gen})
        parts = payload["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()

    if provider == "anthropic":
        # Raw Messages API. Omit temperature so newer models (Opus 4.x / Fable)
        # don't 400; ask for JSON in the prompt and parse it ourselves.
        payload = _http(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            {"model": model, "max_tokens": 2048, "messages": [{"role": "user", "content": prompt}]},
        )
        return "".join(b.get("text", "") for b in payload.get("content", [])
                       if b.get("type") == "text").strip()

    if provider == "openai":
        payload = _http(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            {"model": model, "messages": [{"role": "user", "content": prompt}]},
        )
        return (payload["choices"][0]["message"].get("content") or "").strip()

    return None


def _generate(prompt, temperature=0.4, response_json=False, provider=None, model=None, api_key=None):
    provider = normalize_provider(provider)
    key = _resolve_key(provider, api_key)
    if not key:
        return None
    model = model or default_model(provider)
    try:
        return _call(provider, model, key, prompt, temperature, response_json) or None
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:200]
        except Exception:
            pass
        print(f"[llm] {provider}/{model} HTTP {exc.code}; generation unavailable. {detail}",
              file=sys.stderr)
        return None
    except Exception as exc:
        print(f"[llm] {provider}/{model} call failed ({type(exc).__name__}); generation unavailable.",
              file=sys.stderr)
        return None


def generate_text(prompt, temperature=0.4, provider=None, model=None, api_key=None):
    """Plain-text reply, or None if disabled/failed."""
    return _generate(prompt, temperature, False, provider, model, api_key)


def generate_json(prompt, temperature=0.4, provider=None, model=None, api_key=None):
    """Reply parsed as JSON, or None if disabled/failed."""
    text = _generate(prompt, temperature, True, provider, model, api_key)
    if not text:
        return None
    try:
        return json.loads(_strip_code_fences(text))
    except (json.JSONDecodeError, TypeError):
        return None


def _strip_code_fences(text):
    t = text.strip()
    if t.startswith("```"):
        lines = t.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        t = "\n".join(lines).strip()
    return t


def list_models(provider=None, api_key=None):
    """Return the available model ids for a provider (or [])."""
    provider = normalize_provider(provider)
    key = _resolve_key(provider, api_key)
    if not key:
        return []
    try:
        if provider == "gemini":
            data = _http(
                f"https://generativelanguage.googleapis.com/v1beta/models?key={key}&pageSize=200",
                {}, method="GET")
            out = []
            for m in data.get("models", []):
                if "generateContent" in m.get("supportedGenerationMethods", []):
                    name = m.get("name", "")
                    out.append(name[len("models/"):] if name.startswith("models/") else name)
            return out
        if provider == "anthropic":
            data = _http("https://api.anthropic.com/v1/models?limit=100",
                         {"x-api-key": key, "anthropic-version": "2023-06-01"}, method="GET")
            return [m["id"] for m in data.get("data", [])]
        if provider == "openai":
            data = _http("https://api.openai.com/v1/models",
                         {"Authorization": f"Bearer {key}"}, method="GET")
            ids = [m.get("id", "") for m in data.get("data", [])]
            prefixes = ("gpt", "o1", "o3", "o4", "chatgpt")
            return sorted(i for i in ids if i.startswith(prefixes))
    except Exception:
        return []
    return []


def ping(provider=None, model=None, api_key=None):
    """Quick liveness/quota check. Returns {ok, status, message}."""
    provider = normalize_provider(provider)
    key = _resolve_key(provider, api_key)
    if not key:
        return {"ok": False, "status": "NO_KEY",
                "message": f"No API key set for {PROVIDER_LABELS[provider]}."}
    model = model or default_model(provider)
    try:
        _call(provider, model, key, "ok", temperature=0.0, response_json=False)
        return {"ok": True, "status": "200", "message": f"{provider}/{model} is reachable."}
    except urllib.error.HTTPError as exc:
        reason = {
            429: "rate/quota limit reached", 503: "model temporarily overloaded",
            529: "overloaded", 401: "invalid API key", 403: "not permitted for this key",
            400: "bad request (model name may be invalid)", 404: "model not found",
        }.get(exc.code, "error")
        return {"ok": False, "status": str(exc.code), "message": f"{provider}/{model}: HTTP {exc.code} — {reason}."}
    except Exception as exc:
        return {"ok": False, "status": type(exc).__name__, "message": f"{provider}/{model}: {exc}"}
