"""Model Context Protocol (MCP) server for the Goal Keeper coaching engine.

Exposes the coaching tools — goal classification, effort estimation, goal
decomposition, and daily-time validation — over the MCP **stdio transport**
as JSON-RPC 2.0, so any MCP client (Claude Desktop, an ADK agent, etc.) can
discover and call them.

Dependency-free on purpose: stdlib only (json, sys), matching the rest of the
project. LLM-backed tools (``decompose_goal``) read the provider key from the
environment (``GEMINI_API_KEY`` / ``ANTHROPIC_API_KEY`` / ``OPENAI_API_KEY``),
exactly like ``src/server.py``.

Run:

    python3 -m src.mcp_server              # speaks MCP on stdin/stdout

Register with an MCP client, e.g. Claude Desktop's ``mcpServers`` config:

    {
      "mcpServers": {
        "goal-keeper": {
          "command": "python3",
          "args": ["-m", "src.mcp_server"],
          "cwd": "/absolute/path/to/goal-keeper",
          "env": { "GEMINI_API_KEY": "..." }
        }
      }
    }
"""
import json
import sys

from src.engine import AdaptiveCoachingEngine
from src import security

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "goal-keeper-coach", "version": "1.0.0"}

engine = AdaptiveCoachingEngine()

# ---- tool catalog -----------------------------------------------------------

TOOLS = [
    {
        "name": "classify_goal_type",
        "description": (
            "Classify a natural-language goal into exactly one of: "
            "'Improving an Existing Skill', 'Develop a Habit', "
            "'Learn a Skill for the First Time', 'One-Time Achievement'. "
            "Heuristic — no network, always available."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal_statement": {"type": "string", "description": "The user's goal in plain language."}
            },
            "required": ["goal_statement"],
        },
    },
    {
        "name": "estimate_effort",
        "description": (
            "Estimate total effort in hours (or an ongoing weekly/daily cadence) for a goal, "
            "with reasoning. Heuristic — no network."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal_statement": {"type": "string"},
                "hours_per_week": {"type": "number", "description": "Available hours per week (default 10)."},
            },
            "required": ["goal_statement"],
        },
    },
    {
        "name": "decompose_goal",
        "description": (
            "Break a goal into 1-6 concrete tasks, each a self-contained 30-120 minute chunk "
            "({title, phase, time_estimation}). A habit goal returns a single streak task. "
            "LLM-backed: requires a provider API key in the environment."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal_statement": {"type": "string"},
                "user_level": {"type": "string", "description": "beginner | intermediate | advanced (optional)."},
                "goal_type": {"type": "string", "description": "One of the four goal types (optional)."},
            },
            "required": ["goal_statement"],
        },
    },
    {
        "name": "validate_daily_time",
        "description": (
            "Check a day's task list against the 0-3 hour/day budget. Returns rest_day (0h), "
            "optimal (<=3h), or overload_warning (>3h)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "tasks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"estimated_minutes": {"type": "number"}},
                    },
                    "description": "Tasks, each with an estimated_minutes field.",
                }
            },
            "required": ["tasks"],
        },
    },
]


def _goal(args):
    """Required, length-clamped goal statement."""
    g = security.clean_field(args.get("goal_statement"), security.MAX_MESSAGE_CHARS)
    if not g:
        raise ValueError("goal_statement is required")
    return g


def _call_tool(name, args):
    """Dispatch a tool call to the engine; returns a plain-text result string.
    All string inputs are length-clamped (see src/security.py)."""
    if name == "classify_goal_type":
        return engine.classify_goal_type(_goal(args))
    if name == "estimate_effort":
        estimate, reasoning = engine.estimate_effort(
            _goal(args), float(args.get("hours_per_week", 10))
        )
        return json.dumps({"estimate": estimate, "reasoning": reasoning})
    if name == "decompose_goal":
        tasks = engine.decompose_goal(
            _goal(args),
            user_level=security.clean_field(args.get("user_level"), 40) or None,
            goal_type=security.clean_field(args.get("goal_type"), 60) or None,
        )
        if not tasks:
            return ("Couldn't generate tasks — the AI request limit may have been reached, "
                    "or no provider API key is set in the environment.")
        return json.dumps(tasks)
    if name == "validate_daily_time":
        return json.dumps(engine.validate_daily_time(args.get("tasks", [])))
    raise ValueError(f"Unknown tool: {name}")


# ---- JSON-RPC 2.0 / MCP plumbing --------------------------------------------

def _result(id_, result):
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_, code, message):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def handle(msg):
    """Handle one JSON-RPC request. Returns a response dict, or None for a
    notification (no reply)."""
    method = msg.get("method")
    id_ = msg.get("id")

    if method == "initialize":
        return _result(id_, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })
    if method in ("notifications/initialized", "initialized"):
        return None  # notification — no response
    if method == "ping":
        return _result(id_, {})
    if method == "tools/list":
        return _result(id_, {"tools": TOOLS})
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            text = _call_tool(name, args)
            return _result(id_, {"content": [{"type": "text", "text": text}], "isError": False})
        except Exception as exc:  # surface tool errors as an MCP tool error, not a crash
            msg = security.redact_secrets(f"{type(exc).__name__}: {exc}")
            return _result(id_, {"content": [{"type": "text", "text": msg}], "isError": True})

    if id_ is not None:
        return _error(id_, -32601, f"Method not found: {method}")
    return None  # unknown notification


def main():
    """Read newline-delimited JSON-RPC from stdin, write responses to stdout."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(msg)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
