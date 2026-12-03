"""路径图的共享渲染层。

`PathGraph` 只存显示数据；`dot` 把它渲染成 DOT / SVG；`style` 放两侧一致的
填充色与短名函数。项目特化的部分（规则 → 图的遍历、中文标签映射、参数对象）
留在各项目自己的 `report/paths` 或 `route_graph_ra` 里。
"""

from __future__ import annotations

from .dot import build_dot, dot_to_svg, graphviz_available
from .path_graph import PathGraph
from .style import DEFAULT_EDGE_COLOR, FILL, TARGET_BORDER, TARGET_FILL, short

__all__ = [
    "DEFAULT_EDGE_COLOR",
    "FILL",
    "PathGraph",
    "TARGET_BORDER",
    "TARGET_FILL",
    "build_dot",
    "dot_to_svg",
    "graphviz_available",
    "short",
]
