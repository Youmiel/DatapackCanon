"""与数据包内容无关的通用件。

这里的任何模块都不该 import `datapack_canon.pack` / `datapack_canon.nbt`——依赖只允许从领域层指向
本层。反过来的话就说明某个东西其实不是通用的。
"""

from __future__ import annotations

__all__ = ["graph", "ident", "json"]
