from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from mini_agent.context import SessionContext
from mini_agent.types import ChatModel
from mini_agent.tools import ToolRegistry


ApproveFn = Callable[[str, dict], bool]


class MiniAgent:
    def __init__(
        self,
        *,
        model: ChatModel,
        workspace_root: Path,
        session_file: Path,
        approve: ApproveFn,
        max_steps_per_turn: int = 8,
    ) -> None:
        self._model = model
        self._tools = ToolRegistry(workspace_root=workspace_root)
        self._context = SessionContext(session_file=session_file)
        self._approve = approve
        self._max_steps_per_turn = max_steps_per_turn
        self._context.restore()

    @property
    def messages(self) -> list[dict]:
        return self._context.messages

    async def run_turn(self, user_input: str) -> str:
        self._context.append({"role": "user", "content": user_input})

        final_text = ""
        for _ in range(self._max_steps_per_turn):
            turn = await self._model.complete(self._context.messages, self._tools.schemas)
            assistant_msg = {
                "role": "assistant",
                "content": turn.content,
            }
            self._context.append(assistant_msg)
            final_text = turn.content

            if not turn.tool_calls:
                return final_text

            for call in turn.tool_calls:
                if self._tools.requires_approval(call.name) and not self._approve(call.name, call.arguments):
                    result = {
                        "ok": False,
                        "error": f"Tool {call.name} rejected by approval policy",
                    }
                else:
                    try:
                        result = await self._tools.call(call.name, call.arguments)
                    except Exception as exc:
                        result = {"ok": False, "error": str(exc)}

                self._context.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.name,
                        "content": json.dumps(result, ensure_ascii=True),
                    }
                )

        raise RuntimeError(f"Max steps reached ({self._max_steps_per_turn})")
