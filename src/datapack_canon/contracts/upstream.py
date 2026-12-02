"""跨项目的产物契约：上游必须提供哪些路径，缺失时该说什么。

## 为什么要写成契约

下游项目按**目录约定**去读上游的产物。约定一变，下游拿到的就是「路径不存在」，
而此时最容易被误解成「用户没跑上游命令」——两者的修复方式完全不同。

这里把每个入口的**相对路径、层级（正式产物 / 中间产物）、缺失提示**声明成数据，
让上游可以在自己的测试里断言「契约里声明的路径我确实产出」，下游可以按
`layer` 给出准确的提示而不是笼统的「未找到」。

## 不负责什么

不做合并语义、不做形状归一。这里只回答「在不在」和「缺了该怪谁」。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# 产物层级。
PRODUCED = "produced"
"""正式产物：上游命令的既定输出，文档与 ADR 里有契约。"""

INTERMEDIATE = "intermediate"
"""中间产物：上游构建过程的派生目录（常在 .gitignore 内），需先跑构建步骤。"""


@dataclass(frozen=True)
class Requirement:
    """一个上游产物的路径契约。

    `pattern` 是相对上游根目录的 posix 模式，`{label}` 会按版本标签替换。
    `probe` 是必须存在的子路径——只判目录存在不够，空的 `output/<label>/`
    和「跑成功过」是两回事。
    """

    key: str
    pattern: str
    layer: str
    note: str
    probe: tuple[str, ...] = ()

    def path(self, root: Path, label: str) -> Path:
        return Path(root) / self.pattern.format(label=label)


# RecipeAnalysis 必须提供的产物。
RA_REQUIREMENTS: tuple[Requirement, ...] = (
    Requirement(
        key="recipe-analysis.output",
        pattern="output/{label}",
        layer=PRODUCED,
        note="先跑 `ra run --label <label>` 产出事实与可达性报告",
        probe=("facts", "report"),
    ),
    Requirement(
        key="recipe-analysis.vocabulary",
        pattern="knowledge/maps/vocabulary",
        layer=PRODUCED,
        note="配方知识表随仓库提供；缺失说明 clone 不完整",
        probe=("serializer_station.json",),
    ),
    Requirement(
        key="recipe-analysis.datapack-merged",
        pattern="inputs/{label}/datapack-merged/data",
        layer=INTERMEDIATE,
        note="先跑 `ra inputs init` 生成合并后的数据包",
    ),
    Requirement(
        key="recipe-analysis.structures",
        pattern=".cache",
        layer=INTERMEDIATE,
        note="结构模板来自 datagen 缓存；先跑 `ra inputs init`",
    ),
)

# WorldGenStatsCollector 必须提供的产物。
WGSC_REQUIREMENTS: tuple[Requirement, ...] = (
    Requirement(
        key="collector.run",
        pattern="stats",
        layer=PRODUCED,
        note="先跑采集器产出一轮统计",
        probe=("summary.json",),
    ),
)


@dataclass(frozen=True)
class CheckResult:
    """一个契约的检查结果。"""

    requirement: Requirement
    path: Path
    present: bool
    missing_probes: tuple[str, ...] = field(default=())

    @property
    def problem(self) -> str | None:
        """缺失原因的人话描述；不存在问题时返回 None。"""
        if not self.present:
            return f"{self.requirement.key}: 未找到 {self.path}（{self.requirement.note}）"
        if self.missing_probes:
            joined = "、".join(self.missing_probes)
            return f"{self.requirement.key}: {self.path} 缺少 {joined}（{self.requirement.note}）"
        return None


def check(root: Path, label: str, requirement: Requirement) -> CheckResult:
    """检查单个契约：目录存在，且 `probe` 里的每一项都存在。"""
    path = requirement.path(root, label)
    if not path.exists():
        return CheckResult(requirement=requirement, path=path, present=False)
    missing = tuple(item for item in requirement.probe if not (path / item).exists())
    return CheckResult(
        requirement=requirement,
        path=path,
        present=True,
        missing_probes=missing,
    )


def check_all(
    root: Path,
    label: str,
    requirements: tuple[Requirement, ...] = (),
    *,
    include_intermediate: bool = True,
) -> list[CheckResult]:
    """检查一组契约。默认含中间产物；只想要正式产物时传 `include_intermediate=False`。"""
    out: list[CheckResult] = []
    for requirement in requirements:
        if not include_intermediate and requirement.layer == INTERMEDIATE:
            continue
        out.append(check(root, label, requirement))
    return out


def problems(results: list[CheckResult]) -> list[str]:
    """把所有问题压成一组人话描述，顺序与输入一致。"""
    return [p for p in (result.problem for result in results) if p]
