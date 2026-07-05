# Security

Goal Keeper is a local, dependency-free goal-coaching agent (Python engine +
stdlib HTTP dev server + optional MCP server + hand-built HTML front-end). This
document describes the threat model and the mitigations in the code.

## Assets

- **Provider API keys** (Gemini / Anthropic / OpenAI) — supplied per request or
  via environment variables.
- **User goal data** — goals, tasks, skills, and chat history, stored in the
  browser's `localStorage` (`goals_pool_db`, `experience_profile`, `daily_*`).
- **The LLM agent** itself — it can propose changes to the user's tasks/skills
  through a fixed set of tool-calls.

## Trust boundaries

- **Trusted:** the app's own `situation` strings and tool catalog (author-written).
- **Untrusted:** everything the user or the model produces — goal/task/skill
  titles, chat messages, and the model's raw JSON output. These are treated as
  **data, never as instructions**.

## Threats & mitigations

### 1. Prompt injection / agent hijacking
A malicious goal title, task, or chat message could try to make the model ignore
its rules, change role, or emit arbitrary actions.

- The system prompt explicitly frames goal/task/skill/conversation content as
  **untrusted data**, and forbids following instructions embedded in it
  (`src/engine.py`, `chat_agent`).
- **Structured tool-calls only.** The model must return a fixed JSON shape. The
  front-end never `eval`s model output; it only ever applies a **whitelisted set
  of actions** (`add_task`, `edit_task`, `remove_task`, `set_task_status`,
  `edit_goal`, `add_skill`/`edit_skill`/`remove_skill`, and the daily-planner
  actions). `_normalize_agent_actions` **drops any unknown action** and validates
  every field (types, indices, clamped minutes 30–120, whitelisted goal types).
- **Human-in-the-loop.** No change is applied until the user clicks **Approve** on
  the proposal widget — the model cannot unilaterally mutate anything.
- **Anti-flood.** A single turn can apply at most `MAX_ACTIONS` (24) tool-calls
  (`src/security.py`).

### 2. Resource exhaustion / abuse (DoS)
- Request bodies over `MAX_BODY_BYTES` (256 KB) are rejected with **413** before
  being read into memory (`src/server.py`, `_read_body`).
- Chat history, task/skill/goal lists, and individual fields are **length-clamped
  and count-capped** before reaching the prompt (`src/security.py`:
  `clean_messages`, `clean_task_list`, `clean_skill_list`, `clean_str_list`,
  `clean_field`). Control characters are stripped.

### 3. Secret leakage
- API keys are **never logged** and are **redacted** from any error surfaced to
  the client — `redact_secrets` masks Gemini/Anthropic/OpenAI key shapes and
  `?key=…`/`token=…` URL parameters, so a provider error that embeds the key in a
  URL can't leak it (`src/server.py`, `src/mcp_server.py`).
- Keys are provider-scoped and passed **per request**, with an environment
  fallback (`GEMINI_API_KEY` / `ANTHROPIC_API_KEY` / `OPENAI_API_KEY`); the LLM
  layer never echoes them back in responses.

### 4. Path traversal (static file serving)
- The dev server only serves **bare top-level `*.html` / `*.js`** filenames and
  rejects any path containing `/` or `..` (`src/server.py`, `do_GET`).

### 5. Supply chain
- **Zero third-party dependencies** (`requirements.txt` is empty). All HTTP,
  JSON, and the MCP transport use the Python standard library, minimizing the
  supply-chain attack surface.

## Notes & scope

- This is a **local/dev** application (binds to `127.0.0.1`, keys live in the
  browser or env). It is not hardened for multi-tenant/public deployment — there
  is no authn/authz, rate limiting, or TLS termination here.
- Keys entered in the Settings page are stored in the browser's `localStorage`
  and sent to the local server per request; do not use a shared machine.

## Reporting

This is a course/capstone project. For issues, open a GitHub issue on the repo.
