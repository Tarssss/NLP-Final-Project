from __future__ import annotations

from ..core.base_config import BaseConfig


class PromptTemplate(BaseConfig):
    """Render Python str.format placeholders; missing fields raise KeyError."""

    template: str = ""

    def render(self, **kwargs) -> str:
        return self.template.format(**kwargs)

