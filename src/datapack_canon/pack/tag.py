"""标签表的语法归一与展开。

`tag` 事实的形状：

```json
{"payload": {"tag": "minecraft:armorer/level_1", "registry": "minecraft:villager_trade",
             "values": [...], "nested": [...], "replace": false}}
```

`values` 里有两种写法都要收：

- 字符串，可能是 `#` 开头的嵌套引用（老格式），也可能本身就是另一条 tag 的 id；
- `{id: ...}` 对象（1.21+ 的写法）。

`nested` 是上游单独挑出来的嵌套引用，不带 `#`。归一后统一成一种表示：
**嵌套引用带 `#` 前缀，顺序保持原样**。两者顺序不能拆开重排——展开结果按
首次出现顺序输出，把嵌套项挪到末尾会改变下游看到的顺序。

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
                elif self._row(registry, value) is not None:
                    # 不带 `#` 但确实是本注册表里的标签：1.21 前的写法也要递归。
                    walk(value, depth + 1)
                elif value not in out:
                    out.append(value)

        walk(tag, 0)
        result = tuple(out)
        self._expanded[key] = result
        return result
