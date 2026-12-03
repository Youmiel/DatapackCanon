"""各数据族的语法归一。

依赖方向：`datapack_canon.pack.*` 可以 import `datapack_canon.util` / `datapack_canon.nbt`；各族之间
**互不依赖**（战利品表不认识配方，配方不认识交易）。跨族的共同形状（`{items, tags}`
原料槽、物品栈）已经上提到本层或 `datapack_canon.util`，族内不要再互相 import。
"""

from __future__ import annotations

__all__ = ["loot", "recipe", "tag", "template", "trade"]
