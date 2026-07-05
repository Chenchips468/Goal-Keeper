"""Lightweight, dependency-free security helpers shared by the dev server and the
MCP server: input validation / resource guardrails, prompt-injection hardening,
and secret redaction. Stdlib only (re), matching the rest of the project.

The threat model and how these pieces fit together are documented in SECURITY.md.
"""
import re

# ---- resource guardrails (DoS / abuse limits) -------------------------------
MAX_BODY_BYTES = 2 * 1024 * 1024   # reject request bodies larger than 2 MB (state sync can be large)
MAX_MESSAGES = 60                # chat turns accepted per request
MAX_MESSAGE_CHARS = 4000         # characters per chat message
MAX_LIST_ITEMS = 200             # items in tasks / skills / goal_titles arrays
MAX_FIELD_CHARS = 500            # characters per short string field
MAX_SITUATION_CHARS = 2000       # characters for the (app-provided) situation
MAX_ACTIONS = 24                 # tool-calls applied from a single model turn

# Anything that looks like a provider API key — never echo it into logs/errors.
_SECRET_PATTERNS = [
    re.compile(r"AQ\.[0-9A-Za-z_\-]{15,}"),      # Google (AQ.…)
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),      # Google (AIza…)
    re.compile(r"sk-ant-[0-9A-Za-z_\-]{15,}"),   # Anthropic
    re.compile(r"sk-[0-9A-Za-z_\-]{20,}"),       # OpenAI
    re.compile(r"(?i)(key|api[_-]?key|token)=[0-9A-Za-z_\-\.]{12,}"),  # ?key=… in URLs
]


def redact_secrets(text):
    """Mask anything resembling an API key so it can't land in a log or an error
    surfaced to the client (e.g. a provider URL that embeds ?key=...)."""
    s = str(text)
    for pat in _SECRET_PATTERNS:
        s = pat.sub("[REDACTED]", s)
    return s


def _clip(value, limit):
    """Coerce to str, strip control characters (except tab/newline — they could
    smuggle terminal/log escape tricks), and truncate to `limit`."""
    s = "" if value is None else str(value)
    s = "".join(ch for ch in s if ch >= " " or ch in "\t\n")
    return s[:limit]


def clean_field(value, limit=MAX_FIELD_CHARS):
    return _clip(value, limit)


def clean_messages(raw):
    """Validate/clip a chat-messages array into a bounded list of {role, content}.
    Keeps only the most recent MAX_MESSAGES turns."""
    if not isinstance(raw, list):
        return []
    out = []
    for m in raw[-MAX_MESSAGES:]:
        if not isinstance(m, dict):
            continue
        role = "assistant" if m.get("role") == "assistant" else "user"
        out.append({"role": role, "content": _clip(m.get("content"), MAX_MESSAGE_CHARS)})
    return out


def clean_str_list(raw, limit=MAX_FIELD_CHARS):
    if not isinstance(raw, list):
        return []
    return [_clip(x, limit) for x in raw[:MAX_LIST_ITEMS] if x is not None]


def clean_task_list(raw):
    """current_tasks -> bounded list of {title, status}."""
    if not isinstance(raw, list):
        return []
    out = []
    for t in raw[:MAX_LIST_ITEMS]:
        if isinstance(t, dict):
            out.append({"title": _clip(t.get("title"), MAX_FIELD_CHARS),
                        "status": _clip(t.get("status"), 20)})
    return out


def clean_skill_list(raw):
    """skills -> bounded list of {tag, summary}."""
    if not isinstance(raw, list):
        return []
    out = []
    for s in raw[:MAX_LIST_ITEMS]:
        if isinstance(s, dict):
            out.append({"tag": _clip(s.get("tag"), 60),
                        "summary": _clip(s.get("summary"), MAX_FIELD_CHARS)})
    return out
