"""JSON 读写：UTF-8，失败即报错。

不吞异常：上层项目的红线是「不认识的东西必须留痕」，所以读失败不返回 None，
一律抛 `JsonError`，由调用方登记到台账。

读用 `utf-8-sig`：带 BOM 的文件是现实里会出现的（编辑器、其它工具写出），
容错读它不会掩盖任何结构问题。写一律 `utf-8` 且不带 BOM。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Iterator


class JsonError(ValueError):
    """文件不是合法 JSON，或顶层不是对象。"""


def read_json(path: Path) -> Any:
    """读 JSON。文件不存在、解码失败、语法错误都抛 `JsonError`。"""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise JsonError(f"{path}: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise JsonError(f"{path}: {exc}") from exc


def read_json_object(path: Path) -> dict:
    """读 JSON 并断言顶层是对象。"""
    doc = read_json(path)
    if not isinstance(doc, dict):
        raise JsonError(f"{path}: 顶层不是对象")
    return doc


def dumps(value: object) -> str:
    """稳定的 JSON 文本：compact、不转义非 ASCII、键序按调用方构造顺序。

    用于比较与取摘要——同样的值必须得到同样的字符串，所以不排序、不加空白。
    """
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def write_json(path: Path, obj: Any) -> None:
    """写给人看的 JSON：两空格缩进、末尾换行。目录不存在时自动创建。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def write_jsonl(path: Path, rows: Iterable[dict]) -> int:
    """逐行写 JSONL，键排序（同内容必然同字节），返回行数。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True))
            fh.write("\n")
            count += 1
    return count


def iter_jsonl(path: Path) -> Iterator[dict]:
    """逐行读 JSONL，跳过空行。语法错误原样抛出 `JSONDecodeError`。"""
    with Path(path).open("r", encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)
