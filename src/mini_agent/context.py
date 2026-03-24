from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class SessionContext:
    def __init__(self, session_file: Path) -> None:
        self._session_file = session_file
        self._messages: list[dict[str, Any]] = []

    @property
    def messages(self) -> list[dict[str, Any]]:
        return self._messages

    def restore(self) -> None:
        self._messages.clear()
        if not self._session_file.exists() or self._session_file.stat().st_size == 0:
            return
        with self._session_file.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                self._messages.append(json.loads(line))

    def append(self, message: dict[str, Any]) -> None:
        self._messages.append(message)
        self._session_file.parent.mkdir(parents=True, exist_ok=True)
        with self._session_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(message, ensure_ascii=True) + "\n")
