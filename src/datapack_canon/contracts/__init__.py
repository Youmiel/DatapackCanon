"""跨项目产物的契约。

只声明「上游必须提供什么、长什么样」，不实现合并或归一的逻辑——那在
`datapack_canon.pack` 与上游项目自己的适配器里。
"""

from __future__ import annotations

from .facts import FactRowError, is_fact_row, iter_rows, require_fact_row
from .upstream import (
    INTERMEDIATE,
    PRODUCED,
    RA_REQUIREMENTS,
    WGSC_REQUIREMENTS,
    CheckResult,
    Requirement,
    check,
    check_all,
    problems,
)

__all__ = [
    "INTERMEDIATE",
    "PRODUCED",
    "RA_REQUIREMENTS",
    "WGSC_REQUIREMENTS",
    "CheckResult",
    "FactRowError",
    "Requirement",
    "check",
    "check_all",
    "is_fact_row",
    "iter_rows",
    "problems",
    "require_fact_row",
]
