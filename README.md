# Agent Starter (From Scratch)

A minimal Python agent scaffold that mirrors the core ideas in Kimi Code CLI:

- CLI entrypoint
- Session persistence (JSONL context)
- Iterative agent loop (LLM -> tool calls -> LLM)
- Tool registry (read/write file, shell command)
- Approval policy (`--yolo` or per-call prompt)
- Tests with a scripted mock LLM

## Quick Start

From repo root:

```powershell
uv run --project examples/agent-starter pytest -q
uv run --project examples/agent-starter python -m mini_agent.cli --prompt "list files"
```

Interactive mode:

```powershell
uv run --project examples/agent-starter python -m mini_agent.cli
```

## Layout

- `src/mini_agent/cli.py`: Typer CLI
- `src/mini_agent/agent.py`: main agent loop
- `src/mini_agent/context.py`: JSONL session persistence
- `src/mini_agent/tools.py`: built-in tools + approval gating
- `src/mini_agent/llm.py`: LLM protocol + mock implementation
- `tests/test_agent_loop.py`: loop and persistence tests

## Notes

This starter intentionally uses `MockLLM` by default so it runs without API keys.
Swap in your own model by implementing `ChatModel.complete(...)` in `llm.py`.
