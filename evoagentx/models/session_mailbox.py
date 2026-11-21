"""Local, operator-mediated inference transport for supplementary experiments."""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from .base_model import BaseLLM, LLMResponse


class SessionMailbox(BaseLLM):
    name = "Codex-session-mediated"

    def __init__(self, directory: str):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def generate(self, messages, tools=None):
        request_id = uuid.uuid4().hex
        path = self.directory / f"{request_id}.request.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"id": request_id, "messages": messages, "tools": tools},
                                   ensure_ascii=False), encoding="utf-8")
        temp.replace(path)
        answer = self.directory / f"{request_id}.response.json"
        deadline = time.monotonic() + 1800
        while time.monotonic() < deadline:
            try:
                raw = answer.read_text(encoding="utf-8-sig")
            except (FileNotFoundError, PermissionError):
                # On Windows a just-renamed response can still be held by its writer.
                time.sleep(0.25)
            else:
                payload = json.loads(raw)
                return LLMResponse.model_validate(payload)
        raise TimeoutError(f"No session response within 30 minutes for {request_id}")
