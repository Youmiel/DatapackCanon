"""NBT 文本表示（SNBT）的读取。

只做「文本 → Python 对象」，不认识的东西抛 `SnbtError`。把读到的对象解释成
领域形状（模板里有几个箱子、几个拼图池）是 `datapack_canon.pack.template` 的事。
"""

from __future__ import annotations

from .snbt import SnbtError, SnbtReader, parse_snbt

__all__ = ["SnbtError", "SnbtReader", "parse_snbt"]
