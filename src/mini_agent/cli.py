from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from mini_agent.agent import MiniAgent
from mini_agent.llm import MockLLM

app = typer.Typer(help="Minimal from-scratch CLI agent")


def _approve_factory(yolo: bool):
    def _approve(tool_name: str, arguments: dict) -> bool:
        if yolo:
            return True
        prompt = f"Approve tool '{tool_name}' with args {arguments}? [y/N]: "
        return input(prompt).strip().lower() in {"y", "yes"}

    return _approve


def _build_agent(
    workspace: Path,
    sessions_dir: Path,
    session_id: str,
    yolo: bool,
    max_steps_per_turn: int,
) -> MiniAgent:
    session_file = sessions_dir / session_id / "context.jsonl"
    return MiniAgent(
        model=MockLLM(),
        workspace_root=workspace,
        session_file=session_file,
        approve=_approve_factory(yolo),
        max_steps_per_turn=max_steps_per_turn,
    )


@app.command()
def main(
    prompt: str | None = typer.Option(None, "--prompt", "-p", help="Single prompt then exit"),
    work_dir: Path = typer.Option(Path.cwd(), "--work-dir", "-w", help="Workspace root"),
    sessions_dir: Path = typer.Option(
        Path(".mini_agent/sessions"), "--sessions-dir", help="Session storage root"
    ),
    session: str = typer.Option("default", "--session", "-s", help="Session id"),
    yolo: bool = typer.Option(False, "--yolo", "-y", help="Auto-approve unsafe tools"),
    max_steps_per_turn: int = typer.Option(8, "--max-steps", min=1),
) -> None:
    agent = _build_agent(
        workspace=work_dir.resolve(),
        sessions_dir=sessions_dir,
        session_id=session,
        yolo=yolo,
        max_steps_per_turn=max_steps_per_turn,
    )

    async def _run_once(text: str) -> None:
        reply = await agent.run_turn(text)
        print(reply)

    if prompt is not None:
        asyncio.run(_run_once(prompt))
        return

    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text.lower() in {"exit", "quit"}:
            break
        asyncio.run(_run_once(text))


if __name__ == "__main__":
    app()
