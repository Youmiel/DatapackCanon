"""路径图的显示数据结构。

只存渲染需要的东西，不保留任何规则对象：图由各项目的适配层构造，
渲染层（`datapack_canon.render.dot`）只读这里声明的键。

字段增删要与渲染层一起改，否则 `build_dot()` 会读到不存在的键。
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PathGraph:
    """一张待渲染的图。"""

    nodes: dict[str, dict] = field(default_factory=dict)
    # (source, target, tag) -> (label, tooltip)。
    #
    # 一对端点可以有多条边：同一个物品可能被两张不同的战利品表掉出，
    # 同一个方块可能被两个不同结构生成。合成一条边会把两种来源挤进一个
    # 用 `/` 拼的标签里，读不出来是谁给的。
    edges: dict[tuple[str, str, str], tuple[str, str]] = field(default_factory=dict)
    # 边色按「这条边属于哪条规则 / 哪个组」着色
    edge_colors: dict[tuple[str, str, str], str] = field(default_factory=dict)
    # 虚线边：表示「附加信息」而非前提（如模板出处）
    dashed: set[tuple[str, str, str]] = field(default_factory=set)
    # 条件边：设备 / 工具 / 附魔。它们是 AND 的一员（保留箭头），
    # 但用虚线与独立颜色，免得与「东西从哪来」混为一谈。
    condition_edges: set[tuple[str, str, str]] = field(default_factory=set)
    # 被预算截掉的节点 → 未展开的规则数
    omitted: dict[str, int] = field(default_factory=dict)
    # 因 body 里有 FALSE / UNKNOWN 而未画的节点 → 走不通的规则数。
    # 与 `omitted` 分开：截断是「看得见但没铺开」，这里是「这条途径根本走不通」，
    # 两者的补法不同（前者加预算，后者补事实）。
    blocked: dict[str, int] = field(default_factory=dict)
    rules: set[str] = field(default_factory=set)
    # 单前件规则：不画菱形，直接压成边
    merged: set[str] = field(default_factory=set)
    # 聚合组 → 覆盖的规则数
    groups: dict[str, int] = field(default_factory=dict)
    # 折叠掉的 tag 成员数、停在叶子的条件数，用于统计输出
    folded_tags: int = 0
    condition_leaves: int = 0
    # 折叠进菱形标签的条件条数
    folded_conditions: int = 0
    # 被吸收进表节点标签的假设数
    absorbed_assumptions: int = 0
    # 起点被吸进标签的产物数
    absorbed_roots: int = 0
    # 被折叠进同构聚合边的产物数
    isomorphic: int = 0
    # 被上交到聚合 tag 的成员层节点数
    absorbed_members: int = 0
    # 叶子桶数（与 `groups` 分开：桶是「同类来源 N 条」，组是「同类规则 N 条」）
    buckets: int = 0
    # 折成聚合边的同构簇数（`isomorphic` 记的是这些簇压掉多少条规则）
    isomorphic_clusters: int = 0
    # 压进边的 `table:` 中转节点数
    collapsed_tables: int = 0
    # 聚合组内部的规则全部来自全局起点时，folder 本身没有入边；
    # 这里记下「这个产物是由起点生成的」，供 `absorb_roots` 写进标签。
    # 值形如 {产物: [(起点, 边标签)]}。
    pending_roots: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    # 被预算（`--branches`）挡住、本该进图却没进的节点。
    #
    # `merge_isomorphic` 的「多数成员在图里」判据需要它：默认 `--branches 4`
    # 会把 13 种木台阶只铺开 4 种，不把剩下 9 种算进来，同构簇永远折不动——
    # 两个减噪参数互相压制，用户开了 `--merge-isomorphic` 也只当没开。
    suppressed: set[str] = field(default_factory=set)
    # 这张图是为哪个节点画的。渲染时高亮它——一眼看出「其余都是它的来源」。
    #
    # 存成字段而不是渲染参数：图的主题是图的一部分，`build_dot` / `render_html`
    # 都该读同一处。传参会让两者可能不一致（HTML 标题写 A、图上高亮 B）。
    target: str = ""

    def edge_dropped(self, key: tuple[str, str, str]) -> None:
        """删一条边，同时清掉它在三个旁路集合里的登记。

        三处分开记（颜色、虚线、条件）是为了渲染时不必回查规则；
        删边时漏清一处，会留下指向已删端点的颜色/样式记录。
        """
        self.edges.pop(key, None)
        self.edge_colors.pop(key, None)
        self.dashed.discard(key)
        self.condition_edges.discard(key)

    def forget_nodes(self, nodes: set[str] | list[str]) -> None:
        """删节点与它们的所有边。"""
        doomed = set(nodes)
        for key in [k for k in self.edges if k[0] in doomed or k[1] in doomed]:
            self.edge_dropped(key)
        for node in doomed:
            self.nodes.pop(node, None)
            self.omitted.pop(node, None)
            self.blocked.pop(node, None)
            self.groups.pop(node, None)
        self.rules = {r for r in self.rules if f"rule::{r}" in self.nodes}
