"""事实行的最小形状契约。

消费方读一份 `facts/*.jsonl` 时，真正需要断言的只有「这一行能不能当事实用」：
顶层是对象、有 `payload` 对象；`kind` / `status` / `prov` / `missing` 出现时类型对。

**刻意不校验 `kind` 的取值集合**。种类表属于生产方（RecipeAnalysis 的
`facts/schema.py`），消费方认识新种类是常态；在这里抄一份 `KINDS`，生产方每加
一种就要两边同改，是把重复从解析逻辑搬到常量表。完整校验（`kind` 合法、
`partial` 必须带 `missing`、`failed` 必须带 `error`）留在生产方。

缺失即错误：`payload` 是唯一必填项，没有它的行不是事实，不该被静默当空处理。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

# 出现时必须满足的类型。缺省允许（各 `status` 下键的组合不同）。
_OPTIONAL_TYPES: dict[str, tuple[type, ...]] = {
    "kind": (str,),
    "status": (str,),
    "prov": (dict,),
    "missing": (list, tuple),
    "error": (str,),
}


class FactRowError(ValueError):
    """一行事实不满足最小形状。"""


def require_fact_row(row: object, *, source: str = "") -> dict:
    """校验并返回一行事实。不满足时抛 `FactRowError`，`source` 用于定位。"""
    where = f"{source}: " if source else ""
    if not isinstance(row, dict):
        raise FactRowError(f"{where}事实行不是对象（{type(row).__name__}）")
    payload = row.get("payload")
    if payload is None:
        raise FactRowError(f"{where}缺少 payload")
    if not isinstance(payload, dict):
        raise FactRowError(f"{where}payload 不是对象（{type(payload).__name__}）")
    for key, types in _OPTIONAL_TYPES.items():
        if key in row and not isinstance(row[key], types):
            expected = " / ".join(item.__name__ for item in types)
            raise FactRowError(f"{where}{key} 应是 {expected}，实际是 {type(row[key]).__name__}")
    return row


def is_fact_row(row: object) -> bool:
    """只判断形状，不抛异常。"""
    try:
        require_fact_row(row)
    except FactRowError:
        return False
    return True


def iter_rows(path: Path, *, on_error: str = "raise") -> Iterator[dict]:
    """逐行读 `facts/*.jsonl`，每行过一遍形状校验。

    `on_error="raise"`（默认）遇坏行即停——事实文件坏掉说明上游产物有问题，
    继续读会让下游拿到半份数据；`on_error="skip"` 用于「容错并计数」的调用方，
    计数由调用方自己做。
    """
    if on_error not in ("raise", "skip"):
        raise ValueError(f"on_error 只能是 'raise' 或 'skip'，收到 {on_error!r}")

    with Path(path).open("r", encoding="utf-8-sig") as fh:
        for number, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            source = f"{path}:{number}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                if on_error == "skip":
                    continue
                raise FactRowError(f"{source}: 不是合法 JSON：{exc}") from exc
            try:
                yield require_fact_row(row, source=source)
            except FactRowError:
                if on_error == "raise":
                    raise
