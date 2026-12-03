"""标签表的语法归一与展开。

`tag` 事实的形状：

```json
{"payload": {"tag": "minecraft:armorer/level_1", "registry": "minecraft:villager_trade",
             "values": [...], "nested": [...], "replace": false}}
```

`values` 里有两种写法都要收：

- 字符串：`#` 开头的嵌套引用，或普通实体 id；
- `{id: ...}` 对象（1.21+ 的写法）。

`nested` 是上游单独挑出来的嵌套引用，不带 `#`。归一后统一成一种表示：
**嵌套引用带 `#` 前缀，顺序保持原样**。两者顺序不能拆开重排——展开结果按
首次出现顺序输出，把嵌套项挪到末尾会改变下游看到的顺序。

**裸名一律当实体，不递归。** 曾按「1.21 前可能直接写标签 id」加过一支
「不带 `#` 但确实是本注册表标签就递归」，结果在真实的 vanilla 数据上打穿了：
`terracotta` / `sand` / `dirt` / `ice` / `snow` / `anvil` / `air` / `fire` / `mud` /
`cave_vines` / `stone_bricks` 这些名字**既是方块/物品，又是同名标签**。
递归把「tags/block/terracotta 里的 minecraft:terracotta 这个**方块**」当成了
「对自己的引用」，`visited` 直接把它吃掉，于是该标签少一个成员，
`mineable/pickaxe` 也随之少一整套陶瓦，下游的工具前置静默消失。
26.3 的 `tag.jsonl` 里 84 处「裸名恰好也是标签名」**全部**是这种撞车，
没有一处是真正的裸名嵌套引用——上游已经把嵌套单独放在 `nested` 里。
所以判据只能是 `#` 前缀：要不要递归由**写法**决定，不由「这个名字是否为标签」决定。

展开语义是**「其中有任一个」**：`expand` 取最终条目，去重、保持首现顺序、
带环检测与深度上限。「随机取一个」是另一种语义（战利品表的 tag 条目要求每个
成员各一条规则），不归这里。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

MAX_DEPTH = 8
"""展开深度上限。标签套标签到第 8 层还没到底，基本可以确定数据有问题。"""


@dataclass(frozen=True)
class TagRow:
    """一条 `tag` 事实归一后的样子。

    `members` 保持原始顺序，嵌套引用带 `#` 前缀（`#minecraft:planks`）。
    """

    registry: str
    tag: str
    members: tuple[str, ...] = ()


def _member_id(value: object) -> str | None:
    """字符串或 `{id}` → id 文本；认不出来返回 None。`#` 前缀原样保留。"""
    if isinstance(value, str):
        ident = value.strip()
    elif isinstance(value, dict):
        ident = value.get("id")
        if not isinstance(ident, str):
            return None
        ident = ident.strip()
    else:
        return None
    return ident or None


def normalize_row(payload: object) -> TagRow | None:
    """`tag` 事实的 `payload` → `TagRow`。缺 `registry` / `tag` 时返回 None。"""
    if not isinstance(payload, dict):
        return None
    registry = payload.get("registry")
    tag = payload.get("tag")
    if not isinstance(registry, str) or not isinstance(tag, str):
        return None

    members: list[str] = []
    for raw in payload.get("values") or ():
        ident = _member_id(raw)
        if ident is not None:
            members.append(ident)
    for raw in payload.get("nested") or ():
        ident = _member_id(raw)
        if ident is not None:
            members.append(f"#{ident.lstrip('#')}")

    return TagRow(
        registry=registry,
        tag=tag,
        members=tuple(dict.fromkeys(members)),
    )


class TagTable:
    """`{注册表 → {标签 → TagRow}}`，按需展开并缓存。"""

    def __init__(self, rows: Iterable[TagRow] = ()) -> None:
        self._rows: dict[str, dict[str, TagRow]] = {}
        for row in rows:
            self._rows.setdefault(row.registry, {})[row.tag] = row
        self._expanded: dict[tuple[str, str], tuple[str, ...]] = {}

    def __len__(self) -> int:
        return sum(len(table) for table in self._rows.values())

    def registries(self) -> tuple[str, ...]:
        return tuple(self._rows)

    def _row(self, registry: str, tag: str) -> TagRow | None:
        """按注册表取行。找不到全名时退回短名——两侧的注册表写法不一致。"""
        table = self._rows.get(registry)
        if table is None:
            table = self._rows.get(registry.split(":", 1)[-1])
        return None if table is None else table.get(tag)

    def has(self, registry: str, tag: str) -> bool:
        return self._row(registry, tag) is not None

    def members(self, registry: str, tag: str) -> tuple[str, ...]:
        """原始成员，嵌套引用保持 `#` 前缀、不展开。标签不存在时返回空元组。"""
        row = self._row(registry, tag)
        return () if row is None else row.members

    def expand(self, registry: str, tag: str) -> tuple[str, ...]:
        """递归展开成最终成员，去重并保持首次出现顺序。"""
        key = (registry, tag)
        cached = self._expanded.get(key)
        if cached is not None:
            return cached

        out: list[str] = []
        seen: set[str] = set()
        visited: set[tuple[str, str]] = set()

        def walk(current: str, depth: int) -> None:
            if depth > MAX_DEPTH or (registry, current) in visited:
                return
            visited.add((registry, current))
            row = self._row(registry, current)
            if row is None:
                return
            for value in row.members:
                if value.startswith("#"):
                    walk(value[1:], depth + 1)
                elif value not in seen:
                    # 裸名就是实体 id。**不要**因为「这个名字也是标签」就递归：
                    # 方块/物品名与标签名大量撞车（terracotta、sand、anvil…），
                    # 递归会把标签里的同名实体当成自引用而丢掉。见模块 docstring。
                    #
                    # `seen` 单独记一份而不是 `value not in out`：最大标签
                    # （`blocks_motion_no_leaves` 986 个成员）用线性扫描是 O(n²)。
                    # 实测全 883 个标签 29.4 ms → 5.1 ms，输出逐项相同。
                    seen.add(value)
                    out.append(value)

        walk(tag, 0)
        result = tuple(out)
        self._expanded[key] = result
        return result
