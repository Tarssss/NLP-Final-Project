"""会议室使用情况仪表盘 — 只读聚合模块。

依据：docs/dashboard-spec.md v1.0（§3 指标定义 M1–M11、§4 API 契约）。
"""
from .aggregation import (  # noqa: F401
    DashboardError,
    get_dashboard,
    dashboard_api,
    parse_date,
    parse_room_id,
)

__all__ = [
    "DashboardError",
    "get_dashboard",
    "dashboard_api",
    "parse_date",
    "parse_room_id",
]
