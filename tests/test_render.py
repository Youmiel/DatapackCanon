"""Shared path-graph rendering."""

from __future__ import annotations

from dataclasses import dataclass

from datapack_canon.render import (
    TARGET_BORDER,
    TARGET_FILL,
    PathGraph,
    build_dot,
    graphviz_available,
)


@dataclass(frozen=True)
class _Options:
    rankdir: str = "TB"


def test_renders_nodes_and_edges():
    graph = PathGraph(
        nodes={
            "item:minecraft:x": {"sort": "item", "label": "x"},
            "block:minecraft:y": {"sort": "block", "label": "y"},
        },
        edges={("block:minecraft:y", "item:minecraft:x", "t"): ("获得", "tip")},
    )
    dot = build_dot(graph, _Options())
    assert dot.startswith("digraph sources {")
    assert '"item:minecraft:x"' in dot
    assert '"block:minecraft:y" -> "item:minecraft:x"' in dot
    assert "tooltip=\"tip\"" in dot
    assert dot.endswith("}\n")


def test_target_is_highlighted():
    graph = PathGraph(
        nodes={"item:minecraft:x": {"sort": "item"}, "item:minecraft:y": {"sort": "item"}},
        target="item:minecraft:x",
    )
    dot = build_dot(graph, _Options())
    line = next(item for item in dot.splitlines() if '"item:minecraft:x"' in item)
    assert f'fillcolor="{TARGET_FILL}"' in line
    assert f'color="{TARGET_BORDER}"' in line
    assert "peripheries=2" in line
    assert dot.count("peripheries=2") == 1


def test_rule_shape_switch():
    graph = PathGraph(nodes={"rule::x": {"sort": "rule", "label": "x"}})

    @dataclass(frozen=True)
    class BoxOptions:
        rule_shape: str = "box"

    assert "shape=diamond" in build_dot(graph, _Options())
    assert "shape=box" in build_dot(graph, BoxOptions())


def test_html_label_and_border():
    graph = PathGraph(
        nodes={
            "item:minecraft:x": {"sort": "item", "label": "x", "html": True, "border": "#ff0000"}
        }
    )
    dot = build_dot(graph, _Options())
    assert "label=<x>" in dot
    assert 'color="#ff0000"' in dot


def test_no_duplicate_attribute_keys():
    graph = PathGraph(
        nodes={"item:minecraft:x": {"sort": "item", "root": True, "cut": True}},
        target="item:minecraft:x",
    )
    line = next(item for item in build_dot(graph, _Options()).splitlines() if '"item:minecraft:x"' in item)
    inside = line[line.index("[") + 1 : line.rindex("]")]
    keys = [part.split("=", 1)[0].strip() for part in inside.split(", ")]
    assert len(keys) == len(set(keys))


def test_target_sink_and_compact_layout():
    @dataclass(frozen=True)
    class SinkOptions:
        compact: bool = True
        target_sink: bool = True

    graph = PathGraph(nodes={"item:minecraft:x": {"sort": "item"}}, target="item:minecraft:x")
    dot = build_dot(graph, SinkOptions())
    assert "rank=sink" in dot
    assert "nodesep=0.16" in dot
    assert "fontsize=10" in dot


def test_dot_to_svg_returns_none_without_graphviz(monkeypatch):
    import datapack_canon.render.dot as module

    monkeypatch.setattr(module, "graphviz_available", lambda: False)
    assert module.dot_to_svg("digraph { }") is None


def test_graphviz_available_is_boolean():
    assert isinstance(graphviz_available(), bool)
