"""战利品表的语法归一。

`datapack_canon.pack.loot.syntax` 是树（`Table` / `Pool` / `Entry`），保留 `alternatives`
的分支结构；`datapack_canon.pack.loot.facts` 是摊平（一行一个条目），给需要逐行事实的
消费者。两者共享同一份归一实现，只是视图不同——摊平会丢掉「二选一」与
「两个都给」的区别，所以每个条目带 `weight` / `quality` 与 `group_id` / `group_kind`。
"""

from __future__ import annotations

from .facts import (
    fact_payload,
    flatten_entry,
    flatten_pool,
    table_id_from_file,
    walk_entry,
)
from .syntax import (
    CONTAINER_KINDS,
    ENTRY_KINDS,
    EXCLUDED_ENTRY_KEYS,
    IDENTITY_KEYS,
    MAX_DEPTH,
    SCHEMA_VERSION,
    Entry,
    Pool,
    Table,
    condition_type,
    local_id,
    normalize_conditions,
    normalize_functions,
    normalize_table,
    walk,
)

__all__ = [
    "CONTAINER_KINDS",
    "ENTRY_KINDS",
    "EXCLUDED_ENTRY_KEYS",
    "IDENTITY_KEYS",
    "MAX_DEPTH",
    "SCHEMA_VERSION",
    "Entry",
    "Pool",
    "Table",
    "condition_type",
    "fact_payload",
    "flatten_entry",
    "flatten_pool",
    "local_id",
    "normalize_conditions",
    "normalize_functions",
    "normalize_table",
    "table_id_from_file",
    "walk",
    "walk_entry",
]
