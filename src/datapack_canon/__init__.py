"""数据包的语法归一、跨项目复用件与契约层。

## 这个包负责什么

把同一批数据包的不同方言**归一成唯一的规范形状**，向上层声明
「上游必须提供哪些产物、每个产物长什么样」，并收留两侧需要同一份、
又不依赖各自规则模型的复用件。它不做语义判断、不计算概率、不定义游戏规则。

- `datapack_canon.util` — 与数据包无关的通用件（JSON、哈希、图算法、标识符）
- `datapack_canon.nbt` — SNBT 文本读取
- `datapack_canon.pack` — 各数据族的语法归一（战利品表、配方、交易、标签、模板）
- `datapack_canon.render` — 路线图的共用渲染（`PathGraph` / DOT / 配色常量）
- `datapack_canon.contracts` — 跨项目产物的路径与形状契约

## 边界

语义（`serializer → station`、`legacy 表的映射`）留在使用方的 IR 层；
概率与代价留在使用方的模型层。这里认不出来的键一律进 `missing` / `unparsed`，
由调用方决定报错还是计数——**不静默丢弃**是全部模块的共同约定。

## 形状版本

`SCHEMA_VERSION` 是**每个族各自**的归一后形状版本，不是包版本、也不是输入数据
的版本。形状变了就把对应模块的版本 +1，使用方据此判断是否需要重新 ingest。
各族独立演进，所以没有包级版本号。
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "contracts",
    "nbt",
    "pack",
    "render",
    "util",
]
