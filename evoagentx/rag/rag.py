from __future__ import annotations

from ..core.base_config import BaseConfig


class RAGPipeline(BaseConfig):
    """TODO(UNFINISHED): 文档切分 → 嵌入 → 索引 → 检索 → 后处理 → 读取。"""

    def retrieve(self, query: str, top_k: int = 5) -> list:
        raise NotImplementedError("UNFINISHED: RAGPipeline 尚未实现。")

