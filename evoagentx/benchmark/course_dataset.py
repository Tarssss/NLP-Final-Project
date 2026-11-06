from __future__ import annotations

from ..core.base_config import BaseConfig


class CourseDataset(BaseConfig):
    """课程闭集评测数据适配。

    TODO(UNFINISHED): 标准 Test Set 在截止前 3 周发布；
    此处只定义统一的输入/输出/验收字段。
    """

    def load(self, path: str) -> list[dict]:
        raise NotImplementedError("UNFINISHED: CourseDataset 尚未实现。")

