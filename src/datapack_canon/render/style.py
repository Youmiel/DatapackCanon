"""路径图的通用显示常量。

只放两侧取值完全一致、且与项目规则模型无关的东西：节点填充色、目标高亮色、
默认边色、短名函数。项目特化的中文映射（设备名、边文字、起点名）留在各项目
的 `style` 里——它们依赖 `Rule` 或 `meta` 的取值，不属于通用层。
"""

from __future__ import annotations

# 节点填充色，按排序区分。
FILL = {
    "item": "#dbeafe",
    "block": "#dcfce7",
    "entity": "#fef9c3",
    "tag": "#f3e8ff",
    "table": "#ffe4e6",
    "station": "#e0e7ff",
    "tool": "#ffedd5",
    "enchant": "#fae8ff",
    "structure": "#ccfbf1",
    "world": "#99f6e4",
    "assume": "#e2e8f0",
    "flag": "#f1f5f9",
    "template": "#fde68a",
    "rule": "#f8fafc",
    "group": "#eef2ff",
    "bucket": "#e2e8f0",
    "omitted": "#fff7ed",
}

# 目标物品的高亮。它不是「排序」的一种，而是任何节点都可能承担的角色，
# 所以不进 `FILL`：一个 `item:` 节点既可能是目标，也可能只是中间原料，
# 按排序上色无法区分两者。
#
# 配色要求：与所有 `FILL` 都不同色相（其余是蓝/绿/黄/紫/粉/青的浅色），
# 且深色文字在上面对比度足够。琥珀 `#fde68a` + 深棕边框是唯一不冲突的一组。
TARGET_FILL = "#fde68a"
TARGET_BORDER = "#b45309"

DEFAULT_EDGE_COLOR = "#94a3b8"


def short(value: str) -> str:
    """只为人读的短名；完整 id 留在 tooltip。"""
    return value.replace("minecraft:", "")
