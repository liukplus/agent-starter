from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


Message = dict[str, Any]


@dataclass(slots=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(slots=True)
class AssistantTurn:
    content: str
    tool_calls: list[ToolCall]


class ChatModel(Protocol):
    async def complete(self, messages: list[Message], tools: list[dict[str, Any]]) -> AssistantTurn:
        ...
