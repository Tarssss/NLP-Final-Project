from __future__ import annotations

from .base_config import BaseConfig
from .module_utils import generate_id


class BaseModule(BaseConfig):
    """可注册、可扩展的模块基类。"""

    name: str = ""
    module_id: str = generate_id()

