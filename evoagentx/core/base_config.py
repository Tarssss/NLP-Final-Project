from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class BaseConfig(BaseModel):
    """所有配置与模块对象的基类。

    保留 extra="allow" 以便让 prompt 模板等附加字段可以透传，
    与 EvoAgentX 的 Config.kwargs 思路一致。
    """

    model_config = ConfigDict(extra="allow", arbitrary_types_allowed=True, protected_namespaces=())

    def to_dict(self) -> dict:
        return self.model_dump()

