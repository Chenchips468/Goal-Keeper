# Goal Keeper
### 5-Day AI Agents: Intensive Vibe Coding — Capstone Submission
**Track:** Concierge Agents · **Type:** personal goal-coaching agent

A gamified, conversational coach that turns a plain-language goal ("I want to
practice piano every day") into an ongoing plan: it classifies the goal,
decomposes it into right-sized tasks, schedules a daily set, records your
progress as an experience profile, and recalibrates as you reflect — all through
a **multi-agent** chat where every change is a **human-approved tool-call**.

Built **dependency-free** (empty `requirements.txt`; stdlib only — no SDKs) so
the whole agent stack is transparent and auditable.

---

## Problem

Most people abandon goals not from lack of motivation but from lack of
*structure*: a vague goal ("get good at chess", "practice guitar") never gets
broken into today-sized steps, progress goes unrecorded, and difficulty never
adapts. Generic to-do apps make **you** do that planning work every day.

**Goal Keeper** is the coach that does it for you — and, being a *Concierge*
agent, it's **private by default**: as a guest, your goals, tasks, and experience
live in your browser's `localStorage` (no account, no server copy), and the agent
can only *propose* changes you approve. Optional Google sign-in syncs your plan
across devices, with each account's data kept separate and server-verified.

## Why an agent (and why multi-agent)?

A goal coach is inherently agentic: it must **reason** about a fuzzy goal,
**decide** how to decompose and schedule it, and **act** by mutating a plan over
time as you reflect. The two jobs pull in different directions — *planning*
(turn goals into concrete, time-boxed tasks) vs. *reflecting* (turn finished work
into an experience profile) — so the coach is two specialists (a **Planner** and
a **Mentor**) behind an **Orchestrator**, each with a focused prompt and tool
set, while a deterministic router keeps it to one model call per turn.

---

## Key concepts demonstrated

The capstone asks for **at least three** course concepts. Goal Keeper demonstrates **five**:

| # | Concept (course day) | Where it lives | What it does |
|---|----------------------|----------------|--------------|
| 1 | **Multi-agent systems** (orchestration) | [`src/agents.py`](src/agents.py) | An `Orchestrator` routes each turn to one of two cooperating specialists — **`PlannerAgent`** (tasks / goals / daily plan) or **`MentorAgent`** (experience / reflection) — each with its own system prompt and tool subset. Deterministic router → **one LLM call per turn**. The `/agent_chat` response reports which `agent` handled it. |
| 2 | **MCP server** (Day 2 — Tools & Interoperability) | [`src/mcp_server.py`](src/mcp_server.py) | A stdlib **Model Context Protocol** server (JSON-RPC 2.0 over stdio) exposing the engine's tools (`classify_goal_type`, `estimate_effort`, `decompose_goal`, `validate_daily_time`) via `tools/list` + `tools/call`, so any MCP client (Claude Desktop, an ADK agent) can call them. |
| 3 | **Security & evaluation** (Day 4) | [`src/security.py`](src/security.py), [`SECURITY.md`](SECURITY.md), [`tests/`](tests/) | Input guardrails (size/length/count caps, control-char stripping), prompt-injection hardening (untrusted-data framing + whitelisted tool-calls + action cap), API-key redaction, and a documented threat model. Evaluated by a `unittest` suite that asserts on the exact agent **trajectory**. |
| 4 | **Agent skills** (Day 3) | [`.agents/skills/*/SKILL.MD`](.agents/skills/) | Each engine stage (Goal Identifier, Goal Classifier, Time Estimation, Decomposition Engine, …) is a documented **skill spec** that the engine implements. |
| 5 | **Agent tools / tool use** (Day 2) | [`src/engine.py`](src/engine.py) (`_normalize_agent_actions`), [`agent.js`](agent.js) | The agent acts only through a **validated, whitelisted tool catalog** (`add_task`, `edit_task`, `set_task_status`, `add_skill`, `generate_daily`, …). The front-end never `eval`s output; unknown actions are dropped. |

---

## Architecture

```mermaid
flowchart LR
  UI["Browser UI (agent.js)<br/>chat + Approve/Reject widgets<br/>localStorage: goals / experience"]
  SRV["Dev server (src/server.py)<br/>stdlib HTTP · input guardrails · secret redaction"]
  ORC["Orchestrator (src/agents.py)<br/>router: 1 specialist / turn"]
  PLAN["PlannerAgent<br/>task · goal · daily tools"]
  MENT["MentorAgent<br/>experience · skill tools"]
  ENG["Engine (src/engine.py)<br/>classify · estimate · normalize tools"]
  LLM["LLM layer (src/llm.py)<br/>Gemini / Claude / GPT · stdlib urllib"]
  MCP["MCP server (src/mcp_server.py)<br/>JSON-RPC / stdio"]
  CLIENT["Any MCP client<br/>(Claude Desktop, ADK agent)"]

  UI -->|POST /agent_chat| SRV --> ORC
  ORC --> PLAN & MENT
  PLAN & MENT --> ENG --> LLM
  ORC -->|reply + validated tool-calls| SRV -->|proposal| UI
  CLIENT -->|tools/list · tools/call| MCP --> ENG
```

**Turn lifecycle:** user message → server validates/clamps input → Orchestrator
routes to Planner **or** Mentor (1 LLM call) → engine normalizes the model's
JSON into a **whitelisted, validated action list** → the UI shows a
**Proposed changes** card → the user **Approves/Rejects** each action → only
approved actions mutate the local store.

---

## How to run

```bash
# From the repo root (so `src.` imports resolve):

# 1) The app — opens on add_goal.html; keys can be set in Settings, or seed one:
GEMINI_API_KEY=... python3 -m src.server        # http://127.0.0.1:8000
#   (ANTHROPIC_API_KEY / OPENAI_API_KEY also work; provider/model chosen in Settings)

# 2) The MCP server — speaks MCP on stdin/stdout for any MCP client:
python3 -m src.mcp_server

# 3) Tests (pytest is NOT used — stdlib unittest):
python3 -m unittest tests.test_adaptive_coaching
```

Register the MCP server with a client (e.g. Claude Desktop `mcpServers`):

```json
{ "mcpServers": { "goal-keeper": {
    "command": "python3", "args": ["-m", "src.mcp_server"],
    "cwd": "/absolute/path/to/goal-keeper",
    "env": { "GEMINI_API_KEY": "..." } } } }
```

---

## Why the design choices matter

- **Human-in-the-loop by construction.** The model can *propose* but never
  *apply* — every add/edit/remove/complete is an Approve/Reject proposal. This is
  both a UX and a **security** property: a hijacked prompt can't silently mutate
  your data.
- **Single API call per turn.** The multi-agent router is deterministic, so
  splitting into specialists didn't multiply LLM calls or trip per-minute rate
  limits — a real constraint we designed around.
- **Zero dependencies.** All HTTP, JSON, the LLM transport, and the MCP transport
  use the Python standard library, which minimizes the supply-chain surface and
  keeps every layer readable.

## Repo map

```
src/agents.py       Orchestrator + Planner/Mentor specialist agents  (multi-agent)
src/mcp_server.py   MCP server (JSON-RPC / stdio)                     (interoperability)
src/security.py     guardrails + redaction; see SECURITY.md          (security)
src/engine.py       coaching logic + validated tool normalizers      (tools / skills)
src/llm.py          multi-provider LLM (Gemini / Claude / GPT)
src/server.py       stdlib HTTP dev server (bridges UI ↔ agents)
src/game_master.py  orchestration facade
agent.js            shared front-end chat widget (proposals/apply)
.agents/skills/     SKILL.MD specs per engine stage                  (agent skills)
tests/              unittest suite (trajectory assertions)           (evaluation)
SECURITY.md         threat model + mitigations
```
