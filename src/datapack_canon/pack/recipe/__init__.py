"""配方的语法归一与消费。

一条配方从 JSON 到类型化表示要过三段：

| 模块 | 输入 | 输出 |
|---|---|---|
| `syntax` | 数据包里的配方 JSON | 固定形状的 payload |
| `slots` | 任意含 `{items, tags}` 的值 | 槽位列表（按**值的形状**递归找） |
| `ir` | payload | `RecipeIR`（类型化的槽位、产出、设备） |

`syntax` 是生产者（写 payload），`slots` / `ir` 是消费者（读 payload）。三段
切开是为了让「写」与「读」各自可测，也为了消费者不必知道生产者的方言细节。
"""

from __future__ import annotations

from .ir import KNOWN_KEYS, RecipeIR, Slot
from .slots import expand_slots, ingredient_slots, iter_ingredient_like, pattern_needs_table
from .syntax import (
    CONSUMED_KEYS,
    NAMED_SLOT_KEYS,
    SCHEMA_VERSION,
    SPECIAL_NON_INGREDIENT,
    normalize_recipe,
    parse_ingredient,
    parse_result,
    special_slot,
    split_pattern,
)

__all__ = [
    "CONSUMED_KEYS",
    "KNOWN_KEYS",
    "NAMED_SLOT_KEYS",
    "SCHEMA_VERSION",
    "SPECIAL_NON_INGREDIENT",
    "RecipeIR",
    "Slot",
    "expand_slots",
    "ingredient_slots",
    "iter_ingredient_like",
    "normalize_recipe",
    "parse_ingredient",
    "parse_result",
    "pattern_needs_table",
    "special_slot",
    "split_pattern",
]
