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


def parse_json_from_text(text: str) -> dict[str, Any] | list[Any] | None:
    """Decode an object/array, including JSON wrapped in a Markdown code fence.

    JSONDecoder preserves outer objects containing nested lists; schema validation
    belongs to the caller. Invalid JSON is not silently rewritten.
    """
    try:
        decoded = json.loads(text)
        return decoded if isinstance(decoded, (dict, list)) else None
    except json.JSONDecodeError:
        decoder = json.JSONDecoder()
        for match in re.finditer(r"[\[{]", text):
            try:
                decoded, _ = decoder.raw_decode(text[match.start():])
                if isinstance(decoded, (dict, list)):
                    return decoded
            except json.JSONDecodeError:
                continue
    return None

