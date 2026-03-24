from __future__ import annotations

import asyncio
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    requires_approval: bool


class ToolRegistry:
    def __init__(self, workspace_root: Path) -> None:
        self._workspace_root = workspace_root.resolve()
        self._specs: dict[str, ToolSpec] = {
            "read_file": ToolSpec(
                name="read_file",
                description="Read a UTF-8 text file inside workspace.",
                parameters={
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
                requires_approval=False,
            ),
            "write_file": ToolSpec(
                name="write_file",
                description="Write UTF-8 text to a file inside workspace.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                    },
                    "required": ["path", "content"],
                },
                requires_approval=True,
            ),
            "shell_command": ToolSpec(
                name="shell_command",
                description="Run a shell command in workspace and return output.",
                parameters={
                    "type": "object",
                    "properties": {"command": {"type": "string"}},
                    "required": ["command"],
                },
                requires_approval=True,
            ),
        }

    @property
    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": s.name,
                    "description": s.description,
                    "parameters": s.parameters,
                },
            }
            for s in self._specs.values()
        ]

    def requires_approval(self, tool_name: str) -> bool:
        spec = self._specs.get(tool_name)
        if spec is None:
            raise ValueError(f"Unknown tool: {tool_name}")
        return spec.requires_approval

    async def call(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        match tool_name:
            case "read_file":
                return await self._read_file(arguments)
            case "write_file":
                return await self._write_file(arguments)
            case "shell_command":
                return await self._shell_command(arguments)
            case _:
                raise ValueError(f"Unknown tool: {tool_name}")

    def _resolve_workspace_path(self, raw_path: str) -> Path:
        p = (self._workspace_root / raw_path).resolve()
        if p == self._workspace_root or self._workspace_root in p.parents:
            return p
        raise ValueError(f"Path escapes workspace: {raw_path}")

    async def _read_file(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_workspace_path(str(arguments["path"]))

        def _read() -> str:
            return path.read_text(encoding="utf-8")

        try:
            text = await asyncio.to_thread(_read)
        except FileNotFoundError:
            return {"ok": False, "error": f"File not found: {path}"}
        return {"ok": True, "path": str(path), "content": text}

    async def _write_file(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_workspace_path(str(arguments["path"]))
        content = str(arguments["content"])

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

        await asyncio.to_thread(_write)
        return {"ok": True, "path": str(path), "bytes": len(content.encode("utf-8"))}

    async def _shell_command(self, arguments: dict[str, Any]) -> dict[str, Any]:
        command = str(arguments["command"])

        def _run() -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                command,
                cwd=self._workspace_root,
                shell=True,
                text=True,
                capture_output=True,
                timeout=30,
            )

        result = await asyncio.to_thread(_run)
        stdout = result.stdout[-4000:]
        stderr = result.stderr[-4000:]
        return {
            "ok": result.returncode == 0,
            "returncode": result.returncode,
            "stdout": stdout,
            "stderr": stderr,
            "preview": shlex.quote(command),
        }
