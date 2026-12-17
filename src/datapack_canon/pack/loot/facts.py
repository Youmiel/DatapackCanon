"""战利品表的摊平事实形状：一行一个条目。

摊平会丢掉「二选一」与「两个都给」的区别，所以每个条目带 `weight` / `quality`
（原数据写了才出）与 `group_id` / `group_kind`。需要树形结构的消费者用
`datapack_canon.pack.loot.syntax` 的 `Table`。
"""

from __future__ import annotations

from typing import Any

from .syntax import Entry, Pool, Table, _entry, normalize_table


def walk_entry(node: object, depth: int = 0) -> tuple[list[dict], list[str]]:
    """单个条目树 → 摊平的事实行（父在前，深度优先）。

    需要树形结构的消费者用 `_entry()` / `Table`；这个函数是给「一行一个条目」
    的事实形状用的。分组 id 以 `e0` 为根，与 `flatten_pool` 的 `p<i>e<j>` 同一套写法。
    """
    entry, missing = _entry(node, depth)
    if entry is None:
        return [], missing
    rows: list[dict] = []
    _flatten_tree(entry, "e0", None, None, rows)
    return rows, missing


def flatten_entry(entry: Entry) -> dict:
    """一个条目 → 一行事实。键序固定，产物可比对。

    `weight` / `quality` 只在原数据写了才出：缺省与显式 1 是不同的事实
    （前者「没参与权重竞争」，后者「参与且权重 1」），下游按 `weight ?? 1` 读。

    内联子表（`value` 是表对象）的条目不带 `extra.value`：整张子表会作为
    子行摊到下面，父行再留一份副本会让事实体积翻倍、且与子行不一致。
    父行改留 `extra.inline = true`：孩子已经在同层，「这里本来有一张内联表」
    这件事还得能看见，否则读者无法区分「包了一层内联表」与「什么都没包」。
    """
    row: dict[str, Any] = {
        "kind": entry.kind,
        "name": entry.name,
    }
    if "weight" in entry.raw:
        row["weight"] = _number(entry.weight)
    if entry.quality is not None:
        row["quality"] = _number(entry.quality)
    row["children"] = entry.declared_children
    row["conditions"] = [dict(condition) for condition in entry.conditions]
    row["functions"] = [dict(function) for function in entry.functions]
    extra = entry.extra
    if entry.inline_table is not None:
        extra = {key: value for key, value in extra.items() if key != "value"}
        extra["inline"] = True
    row["extra"] = extra
    return row


def inline_entries(entry: Entry) -> list[Entry]:
    """内联子表（`value` 是表对象）的顶层条目。

    这类条目没有表 id，不能按表引用展开，只能就地求值：`equipment/*` 的
    装备稿件就是这种写法，不摊平则那条产品没有任何事实行。
    子表自己的 `conditions` / `functions` 不往上合——它们描述的是整张子表，
    摊到每个产物上会重复计入。
    """
    doc = entry.inline_table
    if doc is None:
        return []
    table = normalize_table(doc, "inline")
    return [one for pool in table.pools for one in pool.entries]


def _number(value: float) -> int | float:
    """整数权重输出成整数：`20.0` 与 `20` 在下游是同一个值，但前者读起来像浮点统计量。"""
    return int(value) if float(value).is_integer() else value


def _flatten_tree(
    entry: Entry,
    path: str,
    group_id: str | None,
    group_kind: str | None,
    out: list[dict],
) -> None:
    """条目树 → 摊平的事实行（父在前，深度优先）。

    子条目按原顺序摊到同层，带 `group_id`（所在分组）与 `group_kind`
    （`alternatives` / `group` / `sequence`）：只留 `children` 计数的话，
    「二选一」与「两个都给」在事实层面长得一模一样。
    容器自身的行同时带自己的 id 与类型，子条目的 `group_id` 能对上它。

    内联子表的条目按同一套路径缀 `t<下标>` 摊开，分组类型记 `inline_table`：
    它们不在原数据的 `children` 数组里，但产物身份与「表里有什么」同构。
    """
    row = flatten_entry(entry)
    if entry.is_container:
        row["group_id"] = path
        row["group_kind"] = entry.kind
    elif entry.inline_table is not None:
        # 内联父行也是分组来源：子行的 `group_id` 指向它。
        # 不给它 id，子行就引用了一个不存在的分组。
        row["group_id"] = path
        row["group_kind"] = "inline_table"
    elif group_id is not None:
        row["group_id"] = group_id
        row["group_kind"] = group_kind
    out.append(row)
    for index, child in enumerate(entry.children):
        _flatten_tree(child, f"{path}c{index}", path, entry.kind, out)
    for index, child in enumerate(inline_entries(entry)):
        _flatten_tree(child, f"{path}t{index}", path, "inline_table", out)


def flatten_pool(pool: Pool, index: int = 0) -> dict:
    entries: list[dict] = []
    for position, entry in enumerate(pool.entries):
        _flatten_tree(entry, f"p{index}e{position}", None, None, entries)
    return {
        "rolls": pool.rolls,
        "bonus_rolls": pool.bonus_rolls,
        "conditions": [dict(condition) for condition in pool.conditions],
        "entries": entries,
        "functions": [dict(function) for function in pool.functions],
    }


def fact_payload(table: Table) -> dict:
    """归一的表 → 逐条目事实的 payload（键序与历史产物一致）。"""
    return {
        "type": table.kind,
        "dialect": table.dialect,
        "pools": [flatten_pool(pool, index) for index, pool in enumerate(table.pools)],
        "random_sequence": table.random_sequence,
        "table": table.id,
    }


def table_id_from_file(rel: str) -> str:
    """`.../data/minecraft/loot_table/blocks/stone.json` → `minecraft:blocks/stone`。"""
    for marker in ("/loot_table/", "/loot_tables/"):
        if marker in rel:
            head, _, tail = rel.partition(marker)
            return f"{head.rsplit('/', 1)[-1]}:{tail[:-5]}"
    return rel[:-5] if rel.endswith(".json") else rel
