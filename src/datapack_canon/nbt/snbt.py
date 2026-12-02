"""最小 SNBT 读取器。

结构模板的第一手是服务端 jar 内层的 `.nbt`，由 datagen 的 `--dev` 转成文本
SNBT；反编译源码树里的同名副本 palette 被抹空，不能作为方块身份来源。两种
来源都由调用方解码成文本再交给这里。

## 不引第三方 NBT 库

转换交给 jar 自带的 datagen（`--dev`），这里只读文本。自写读取器比引入依赖便宜，
且 `net.minecraft.data.Main` 已顺带做了 `DataFixTypes.STRUCTURE` 升级与
`packBlockState` 归一——那些才是不自写转换器的真正原因。

## 省略了什么

一是数值的宽度与类型（`1b` / `1s` / `1f` 一律退化为 int 或 float），
二是整型数组的类型前缀含义（`[I;` / `[L;` / `[B;` 统一当成 list）。
结构模板只用到方块名、物品 id 与槽位这些字符串与计数。
"""

from __future__ import annotations


class SnbtError(ValueError):
    """SNBT 文本不可解析。"""


class SnbtReader:
    """最小 SNBT 读取器：对象、数组、字符串、数字、布尔。"""

    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def parse(self) -> object:
        value = self._value()
        self._ws()
        if self.pos != len(self.text):
            raise SnbtError(f"位置 {self.pos} 后有多余内容")
        return value

    def _ws(self) -> None:
        while self.pos < len(self.text) and self.text[self.pos] in " \t\r\n":
            self.pos += 1

    def _value(self) -> object:
        self._ws()
        if self.pos >= len(self.text):
            raise SnbtError("意外结束")
        ch = self.text[self.pos]
        if ch == "{":
            return self._compound()
        if ch == "[":
            return self._list()
        if ch in "\"'":
            return self._quoted(ch)
        return self._bare()

    def _compound(self) -> dict:
        self.pos += 1  # {
        out: dict = {}
        while True:
            self._ws()
            if self.pos >= len(self.text):
                raise SnbtError("compound 未闭合")
            if self.text[self.pos] == "}":
                self.pos += 1
                return out
            key = self._key()
            self._ws()
            if self.pos >= len(self.text) or self.text[self.pos] != ":":
                raise SnbtError(f"键 {key!r} 后缺冒号")
            self.pos += 1
            out[key] = self._value()
            self._ws()
            if self.pos < len(self.text) and self.text[self.pos] == ",":
                self.pos += 1

    def _list(self) -> list:
        self.pos += 1  # [
        out: list = []
        # 类型前缀如 `[I;`、`[L;`、`[B;` 只在整型数组出现，这里按通用数组处理
        if (
            self.pos + 1 < len(self.text)
            and self.text[self.pos] in "ILBX"
            and self.text[self.pos + 1] == ";"
        ):
            self.pos += 2
        while True:
            self._ws()
            if self.pos >= len(self.text):
                raise SnbtError("list 未闭合")
            if self.text[self.pos] == "]":
                self.pos += 1
                return out
            out.append(self._value())
            self._ws()
            if self.pos < len(self.text) and self.text[self.pos] == ",":
                self.pos += 1

    def _key(self) -> str:
        self._ws()
        if self.pos < len(self.text) and self.text[self.pos] in "\"'":
            ch = self.text[self.pos]
            return str(self._quoted(ch))
        start = self.pos
        while self.pos < len(self.text) and self.text[self.pos] not in ":,{}[] \t\r\n":
            self.pos += 1
        if start == self.pos:
            raise SnbtError("空键")
        return self.text[start : self.pos]

    def _quoted(self, quote: str) -> str:
        self.pos += 1
        buf: list[str] = []
        while self.pos < len(self.text):
            ch = self.text[self.pos]
            if ch == "\\" and self.pos + 1 < len(self.text):
                buf.append(self.text[self.pos + 1])
                self.pos += 2
                continue
            if ch == quote:
                self.pos += 1
                return "".join(buf)
            buf.append(ch)
            self.pos += 1
        raise SnbtError("字符串未闭合")

    def _bare(self) -> object:
        start = self.pos
        while self.pos < len(self.text) and self.text[self.pos] not in ",}] \t\r\n":
            self.pos += 1
        token = self.text[start : self.pos]
        if not token:
            raise SnbtError("空值")
        # 数值后缀与布尔后缀都可能出现（`1b`、`false`），先去后缀再判
        lowered = token.rstrip("bBsSlLfFdD")
        if lowered in ("true", "false"):
            return lowered == "true"
        try:
            return int(lowered)
        except ValueError:
            pass
        try:
            return float(lowered)
        except ValueError:
            return token


def parse_snbt(text: str) -> object:
    """SNBT 文本 → Python 对象。"""
    return SnbtReader(text).parse()
