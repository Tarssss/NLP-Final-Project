from __future__ import annotations

import os
from typing import Any
from .hkgai_model import HKGAILM


class DeepSeekLLM(HKGAILM):
    """Optional compatible adapter; the course's default configuration uses HKGAI."""
    name = "DeepSeekLLM"

    def __init__(self, base_url: str = "https://api.deepseek.com", model: str = "deepseek-chat",
                 api_key: str | None = None, **kwargs: Any):
        key = api_key or os.getenv("DEEPSEEK_API_KEY")
        if not key:
            raise ValueError("Missing DEEPSEEK_API_KEY")
        super().__init__(base_url=base_url, model=model, api_key=key, **kwargs)
