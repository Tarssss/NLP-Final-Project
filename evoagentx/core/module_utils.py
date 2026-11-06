from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any


def generate_id() -> str:
    return uuid.uuid4().hex[:16]


def get_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_json_from_text(text: str) -> dict[str, Any] | None:
    """从 LLM 输出中尽力抽取 JSON（对象或数组）。

    TODO(UNFINISHED): 接入 schema 校验与修复（对齐 EvoAgentX 的 LLMOutputParser）。
    """
    match = re.search(r"\[.*\]", text, flags=re.DOTALL) or re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None

