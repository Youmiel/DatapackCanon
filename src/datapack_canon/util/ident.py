"""标识符的短名与命名空间剥离。

数据包里的 ID 有两种形态：带命名空间（`minecraft:iron_ingot`）与不带
（`iron_ingot`）。两个上层项目各自写过 1–3 行版本，口径略有出入（有的剥
所有冒号前段，有的只剥 `minecraft:`）。这里给出两个明确语义的函数，按需要选。
"""

from __future__ import annotations

DEFAULT_NAMESPACE = "minecraft"


def local_id(ident: str) -> str:
    """剥掉命名空间：`minecraft:blocks/stone` → `blocks/stone`。

    只切第一个冒号。`minecraft:a:b` 这种不该出现，真出现了也按 `a:b` 保留，
    因为后半段可能本身就是路径的一部分。
    """
    return ident.split(":", 1)[-1]


def namespace_of(ident: str) -> str:
    """取命名空间；没有冒号时返回 `minecraft`。"""
    head, sep, _ = ident.partition(":")
    return head if sep else DEFAULT_NAMESPACE
