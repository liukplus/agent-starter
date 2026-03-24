from __future__ import annotations

import os

from mini_agent.types import AssistantTurn, ChatModel, ToolCall


class MockLLM(ChatModel):
    """Very small rule-based model for local development without API keys."""

    async def complete(self, messages: list[dict], tools: list[dict]) -> AssistantTurn:
        del tools
        if not messages:
            return AssistantTurn(content="", tool_calls=[])

        last = messages[-1]
        role = last.get("role")

        if role == "tool":
            content = str(last.get("content", ""))
            return AssistantTurn(content=f"Tool result received:\n{content}", tool_calls=[])

        if role == "user":
            text = str(last.get("content", "")).lower()
            if "list files" in text or "ls" in text:
                command = "dir /b" if os.name == "nt" else "ls -1"
                return AssistantTurn(
                    content="I will list files using the shell tool.",
                    tool_calls=[
                        ToolCall(
                            id="call_1",
                            name="shell_command",
                            arguments={"command": command},
                        )
                    ],
                )
            return AssistantTurn(content="No tool call needed. " + str(last.get("content", "")), tool_calls=[])

        return AssistantTurn(content="Ready.", tool_calls=[])


class ScriptedLLM(ChatModel):
    """Deterministic LLM for tests."""

    def __init__(self, turns: list[AssistantTurn]) -> None:
        self._turns = list(turns)

    async def complete(self, messages: list[dict], tools: list[dict]) -> AssistantTurn:
        del messages, tools
        if not self._turns:
            return AssistantTurn(content="", tool_calls=[])
        return self._turns.pop(0)
