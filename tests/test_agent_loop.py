from __future__ import annotations

import json
from pathlib import Path

from mini_agent.agent import MiniAgent
from mini_agent.llm import ScriptedLLM
from mini_agent.types import AssistantTurn, ToolCall


def test_tool_call_loop_and_persistence(tmp_path: Path) -> None:
    session_file = tmp_path / "sessions" / "s1" / "context.jsonl"

    llm = ScriptedLLM(
        [
            AssistantTurn(
                content="Calling tool",
                tool_calls=[
                    ToolCall(
                        id="c1",
                        name="write_file",
                        arguments={"path": "note.txt", "content": "hello"},
                    )
                ],
            ),
            AssistantTurn(content="Done", tool_calls=[]),
        ]
    )

    agent = MiniAgent(
        model=llm,
        workspace_root=tmp_path,
        session_file=session_file,
        approve=lambda _name, _args: True,
    )

    result = __import__("asyncio").run(agent.run_turn("create a note"))
    assert result == "Done"
    assert (tmp_path / "note.txt").read_text(encoding="utf-8") == "hello"

    lines = session_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 4
    parsed = [json.loads(line) for line in lines]
    assert parsed[0]["role"] == "user"
    assert any(m.get("role") == "tool" for m in parsed)


def test_approval_rejection_records_error(tmp_path: Path) -> None:
    session_file = tmp_path / "sessions" / "s2" / "context.jsonl"

    llm = ScriptedLLM(
        [
            AssistantTurn(
                content="Need command",
                tool_calls=[
                    ToolCall(
                        id="c2",
                        name="shell_command",
                        arguments={"command": "echo hi"},
                    )
                ],
            ),
            AssistantTurn(content="Handled", tool_calls=[]),
        ]
    )

    agent = MiniAgent(
        model=llm,
        workspace_root=tmp_path,
        session_file=session_file,
        approve=lambda _name, _args: False,
    )

    result = __import__("asyncio").run(agent.run_turn("run shell"))
    assert result == "Handled"

    messages = [json.loads(line) for line in session_file.read_text(encoding="utf-8").splitlines()]
    tool_msg = next(m for m in messages if m.get("role") == "tool")
    tool_payload = json.loads(tool_msg["content"])
    assert tool_payload["ok"] is False
    assert "rejected" in tool_payload["error"]
