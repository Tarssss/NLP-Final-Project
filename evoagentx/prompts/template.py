from __future__ import annotations

from ..core.base_config import BaseConfig


class PromptTemplate(BaseConfig):
    """最小 prompt 模板：支持 {变量} 替换。

    TODO(UNFINISHED): 加入 Jinja 风格条件/循环、版本管理与回滚。
    """

    template: str = ""

    def render(self, **kwargs) -> str:
        return self.template.format(**kwargs)

