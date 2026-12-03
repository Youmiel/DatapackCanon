"""Trade normalization, utility modules, and contract checks."""

from __future__ import annotations

import pytest

from datapack_canon.contracts import INTERMEDIATE, RA_REQUIREMENTS, check, check_all, problems
from datapack_canon.pack.trade import count_range, level, parse_item_stack, segment, trade_id
from datapack_canon.util.graph import component_members, cycles_of, strongly_connected
from datapack_canon.util.ident import local_id, namespace_of
from datapack_canon.util.json import JsonError, dumps, iter_jsonl, read_json, read_json_object, write_json, write_jsonl


# ---------------------------------------------------------------- trade


def test_parse_item_stack_variants():
    assert parse_item_stack("minecraft:a") == {"id": "minecraft:a", "count": 1}
    assert parse_item_stack({"item": "minecraft:a", "count": 3}) == {"id": "minecraft:a", "count": 3}
    assert parse_item_stack({"id": "minecraft:a", "amount": 2}) == {"id": "minecraft:a", "count": 2}
    assert parse_item_stack({"id": "minecraft:a", "extra_key": 1})["extra"] == {"extra_key": 1}
    assert parse_item_stack({"count": 1}) is None


def test_trade_path_helpers():
    label = "data/minecraft/villager_trade/armorer/1/armorer_buy.json"
    assert trade_id(label, "villager_trade", "minecraft") == "minecraft:armorer/1/armorer_buy"
    assert segment(label, "villager_trade", 0) == "armorer"
    assert segment(label, "villager_trade", 1) == "1"
    assert level(label, "villager_trade") == 1
    assert level("data/minecraft/villager_trade/armorer/level_2.json", "villager_trade") == 2


def test_count_range_detects_two_sided_interval():
    assert count_range({"min": 5, "max": 64}) == (5.0, 64.0)


def test_count_range_single_sided_has_no_upper():
    assert count_range({"min": 7}) == (7.0, None)


def test_count_range_rejects_non_intervals():
    assert count_range(3) is None
    assert count_range({"max": 9}) is None
    assert count_range({"min": True, "max": 4}) is None
    assert count_range({"min": "5", "max": 9}) is None


# ---------------------------------------------------------------- graph


def test_strongly_connected_groups_cycles():
    graph = {"a": {"b"}, "b": {"a"}, "c": {"a"}}
    component = strongly_connected(graph)
    assert component["a"] == component["b"]
    assert component["c"] != component["a"]


def test_strongly_connected_accepts_isolated_nodes():
    component = strongly_connected({"a": {"b"}}, nodes={"z"})
    assert "z" in component


def test_cycles_of_finds_self_loop():
    assert cycles_of({"a": {"a"}}) == (("a",),)


def test_component_members_is_sorted():
    component = strongly_connected({"b": {"a"}, "a": {"b"}})
    members = component_members(component)
    assert all(group == sorted(group) for group in members.values())


# ---------------------------------------------------------------- ident


def test_local_id_and_namespace():
    assert local_id("minecraft:blocks/stone") == "blocks/stone"
    assert namespace_of("minecraft:stone") == "minecraft"
    assert namespace_of("stone") == "minecraft"
    assert namespace_of("custom:thing") == "custom"


# ---------------------------------------------------------------- json


def test_json_roundtrip(tmp_path):
    target = tmp_path / "value.json"
    write_json(target, {"b": 2, "a": "中文"})
    assert read_json(target) == {"b": 2, "a": "中文"}
    assert read_json_object(target) == {"b": 2, "a": "中文"}


def test_json_rejects_non_object_top_level(tmp_path):
    target = tmp_path / "array.json"
    target.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(JsonError):
        read_json_object(target)


def test_json_tolerates_bom(tmp_path):
    target = tmp_path / "bom.json"
    target.write_bytes(b"\xef\xbb\xbf{\"a\": 1}")
    assert read_json(target) == {"a": 1}


def test_jsonl_roundtrip(tmp_path):
    target = tmp_path / "rows.jsonl"
    count = write_jsonl(target, [{"b": 2, "a": 1}, {"a": 3}])
    assert count == 2
    assert list(iter_jsonl(target)) == [{"a": 1, "b": 2}, {"a": 3}]


def test_dumps_is_compact_and_key_order_preserved():
    assert dumps({"b": 1, "a": 2}) == '{"b":1,"a":2}'


# ---------------------------------------------------------------- contracts


def test_all_requirements_missing_on_empty_root(tmp_path):
    results = check_all(tmp_path, "26.3", RA_REQUIREMENTS)
    assert len(results) == len(RA_REQUIREMENTS)
    assert all(not result.present for result in results)
    assert len(problems(results)) == len(RA_REQUIREMENTS)


def test_produced_only_skips_intermediate(tmp_path):
    results = check_all(tmp_path, "26.3", RA_REQUIREMENTS, include_intermediate=False)
    assert all(result.requirement.layer != INTERMEDIATE for result in results)


def test_probe_detects_empty_produced_directory(tmp_path):
    requirement = RA_REQUIREMENTS[0]
    requirement.path(tmp_path, "26.3").mkdir(parents=True)
    result = check(tmp_path, "26.3", requirement)
    assert result.present
    assert result.missing_probes
    assert result.problem is not None


def test_satisfied_requirement_has_no_problem(tmp_path):
    requirement = RA_REQUIREMENTS[0]
    base = requirement.path(tmp_path, "26.3")
    for probe in requirement.probe:
        (base / probe).mkdir(parents=True, exist_ok=True)
    result = check(tmp_path, "26.3", requirement)
    assert result.problem is None
