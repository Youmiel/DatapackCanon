"""`PathGraph` → DOT / SVG。

渲染策略差异通过 `options` 上的可选属性读取（缺省即 RA 的经典样式）：

| 属性 | 缺省 | 作用 |
|---|---|---|
| `rankdir` | `"TB"` | 图走向 |
| `compact` | `False` | 更紧的间距与更小的字号 |
| `rule_shape` | `"diamond"` | 规则节点用菱形（AND 组）还是矩形 |
| `item_ellipse` | `False` | 物品节点用椭圆 |
| `target_sink` | `False` | 把目标节点钉在 sink 层 |
| `edge_constraint` | `False` | 虚线边不参与层级计算 |

节点 dict 里的可选键（都在各项目自己的 `Builder` 里写）：

- `html`：label 用 Graphviz HTML-like label（可放宽行距）；
- `border`：节点边框按成本比着色；
- `cut`：被截断的节点画成虚线；
- `tooltip`：缺省用节点 id。

这些属性用 `getattr` 读取而不是要求统一的 `PathOptions` 类型：两侧的参数类
各自演进，渲染层只关心这六个开关。
"""

from __future__ import annotations

import subprocess
from typing import Any

from .path_graph import PathGraph
from .style import DEFAULT_EDGE_COLOR, FILL, TARGET_BORDER, TARGET_FILL, short


def graphviz_available() -> bool:
    """`dot` 在不在 PATH 上。"""
    try:
        subprocess.run(["dot", "-V"], check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    return True


def _attr(text: Any) -> str:
    """DOT 属性值转义。双引号会提前结束属性，换行在 DOT 里必须是 `\\n`。"""
    return str(text).replace('"', "'").replace("\n", "\\n")


def build_dot(graph: PathGraph, options: Any = None) -> str:
    """`PathGraph` → DOT 文本。

    不写图内标题。参数与计数由 HTML 的文字区承担：图内标题在放大的图里会
    跟着缩成一条细线，而它恰恰是最需要看清的部分。
    """
    rankdir = getattr(options, "rankdir", "TB")
    compact = bool(getattr(options, "compact", False))
    rule_shape = getattr(options, "rule_shape", "diamond")
    item_ellipse = bool(getattr(options, "item_ellipse", False))
    target_sink = bool(getattr(options, "target_sink", False))
    edge_constraint = bool(getattr(options, "edge_constraint", False))

    node_font = 10 if compact else 11
    edge_font = 8 if compact else 9
    nodesep = "0.16" if compact else "0.20"
    ranksep = "0.48" if compact else "0.60"
    node_margin = "0.10,0.04" if compact else "0.12,0.05"

    lines = [
        "digraph sources {",
        f"  rankdir={rankdir};",
        f"  nodesep={nodesep}; ranksep={ranksep};",
        "  bgcolor=white;",
        '  node [shape=box, style="filled,rounded", fontname="Microsoft YaHei",'
        f' fontsize={node_font}, penwidth=0.8, margin="{node_margin}"];',
        '  edge [fontname="Microsoft YaHei",'
        f' fontsize={edge_font}, arrowsize=0.6, penwidth=1.2];',
    ]

    for key, info in graph.nodes.items():
        sort = info.get("sort", "item")
        label_text = info.get("label") or short(key)
        # HTML-like label 允许用 <TABLE> 控制行距；其余节点走普通字符串。
        label_attr = f"<{label_text}>" if info.get("html") else f'"{_attr(label_text)}"'
        tooltip = _attr(info["tooltip"]) if info.get("tooltip") is not None else _attr(key)

        if sort == "rule":
            if rule_shape == "box":
                # 动作节点文字多，用矩形（菱形要按对角线撑开，极浪费）。
                rule_style = "dashed,filled" if info.get("cut") else "rounded,filled"
                rule_border = info.get("border") or "#94a3b8"
                lines.append(
                    f'  "{_attr(key)}" [shape=box, style="{rule_style}",'
                    f' fillcolor="{FILL["rule"]}",'
                    f' color="{_attr(rule_border)}", label={label_attr}, fontsize=9,'
                    f' margin="0.08,0.03", fontcolor="#334155",'
                    f' tooltip="{tooltip}"];'
                )
            else:
                # 菱形：它代表「一条规则的全部前置」这个 AND 组。
                # 标签常有两三行（类别 / 工具 / 附魔），而菱形的文字矩形必须
                # 完全内切于斜边，所以 margin 要比其它节点大得多。
                lines.append(
                    f'  "{_attr(key)}" [shape=diamond, fillcolor="{FILL["rule"]}",'
                    f' color="#94a3b8", label={label_attr}, fontsize=9,'
                    f' margin="0.20,0.10", fontcolor="#334155",'
                    f' tooltip="{tooltip}"];'
                )
            continue

        if sort in {"group", "bucket"}:
            fill = FILL["group"] if sort == "group" else FILL["bucket"]
            border = "#6366f1" if sort == "group" else "#94a3b8"
            font = "#3730a3" if sort == "group" else "#334155"
            lines.append(
                f'  "{_attr(key)}" [shape=folder, style="filled",'
                f' fillcolor="{fill}", color="{border}", fontcolor="{font}",'
                f' fontsize="10", label={label_attr},'
                f' tooltip="{tooltip}"];'
            )
            continue

        if sort in {"omitted", "blocked"}:
            fill = FILL["omitted"] if sort == "omitted" else "#fef2f2"
            border = "#fb923c" if sort == "omitted" else "#dc2626"
            font = "#9a3412" if sort == "omitted" else "#991b1b"
            lines.append(
                f'  "{_attr(key)}" [shape=note, style="dashed,filled",'
                f' fillcolor="{fill}", color="{border}", fontcolor="{font}",'
                f' fontsize="9", label={label_attr},'
                f' tooltip="{tooltip}"];'
            )
            continue

        # 用 dict 而不是 list：目标高亮要覆盖 root / leaf / cut 的样式，
        # list 里重复的属性键虽然 Graphviz 也认（取最后一次），但 `.dot`
        # 是给人读的，同一个属性出现两次会让人怀疑哪一个是生效的。
        attrs: dict[str, str] = {
            "label": label_attr,
            "fillcolor": f'"{FILL.get(sort, "#f8fafc")}"',
            "tooltip": f'"{tooltip}"',
        }
        if item_ellipse and sort == "item":
            # 物品名短，椭圆比矩形省一圈边距，也和动作的矩形在形状上区分开。
            attrs["shape"] = "ellipse"
        if sort == "template":
            attrs["shape"] = "note"
        if info.get("root"):
            attrs.update(shape="ellipse", penwidth="1.8", color='"#334155"')
        if info.get("leaf"):
            attrs["color"] = '"#0f766e"'
        if info.get("cut"):
            attrs.update(style='"dashed,filled"', color='"#94a3b8"')
        if info.get("border"):
            attrs["color"] = f'"{_attr(info["border"])}"'
        if key == graph.target:
            # 目标最后写，压过上面的 root / leaf / cut。目标同时是起点或
            # 叶子时，「这是本图的主角」比「它是哪种节点」更该被看见。
            #
            # 加粗 + 双层边框 + 换色，三个通道一起标：只换色的话，色觉差异
            # 与黑白打印两种情况都区分不出来。
            attrs.update(
                fillcolor=f'"{TARGET_FILL}"',
                color=f'"{TARGET_BORDER}"',
                penwidth="2.4",
                peripheries="2",
                fontsize="13",
                fontcolor='"#78350f"',
            )
        lines.append(
            f'  "{_attr(key)}" [{", ".join(f"{k}={v}" for k, v in attrs.items())}];'
        )

    if target_sink and graph.target and graph.target in graph.nodes:
        # 产物永远沉在整张图最下面（或 LR 下的最右端）。
        lines.append(f'  {{ rank=sink; "{_attr(graph.target)}"; }}')

    for (source, target, tag), (label, tooltip) in sorted(graph.edges.items()):
        color = graph.edge_colors.get((source, target, tag), DEFAULT_EDGE_COLOR)
        extra = ""
        if (source, target, tag) in graph.dashed:
            extra = ", style=dashed, arrowhead=none"
            if edge_constraint:
                # 环边不参与层级计算：否则会把 target 从最底部推起来。
                extra += ", constraint=false"
        elif (source, target, tag) in graph.condition_edges:
            # 条件是 AND 的一员，箭头保留；虚线 + 独立颜色表示「它不给东西」。
            extra = ", style=dashed"
        if label == "（环）":
            # 环边是结构事实（合成 ↔ 分解），不是获取途径，画弱一点。
            extra = ", style=dashed"
        lines.append(
            f'  "{_attr(source)}" -> "{_attr(target)}" [label="{_attr(label)}",'
            f' color="{color}", fontcolor="{color}",'
            f' tooltip="{_attr(tooltip)}"{extra}];'
        )

    lines.append("}")
    return "\n".join(lines) + "\n"


def dot_to_svg(dot_text: str) -> str | None:
    """DOT → SVG；`dot` 缺失或语法错误时返回 `None`。"""
    if not graphviz_available():
        return None
    try:
        result = subprocess.run(
            ["dot", "-Tsvg"],
            input=dot_text.encode("utf-8"),
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.decode("utf-8", errors="replace")
