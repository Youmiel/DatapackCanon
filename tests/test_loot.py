"""Loot table normalization: both dialects, tree shape, flattened facts."""

from __future__ import annotations

from datapack_canon.pack.loot import fact_payload, normalize_table, table_id_from_file, walk_entry


def test_modern_table_dialect_and_kind():
    doc = {
        "type": "minecraft:chest",
        "random_sequence": "minecraft:chests/simple_dungeon",
        "pools": [
            {
                "rolls": 1,
                "entries": [
                    {"type": "minecraft:item", "name": "minecraft:bone", "weight": 5},
                    {"type": "minecraft:item", "name": "minecraft:gunpowder", "weight": 3},
                ],
            }
        ],
    }
    table = normalize_table(doc, "minecraft:chests/simple_dungeon")
    assert table.dialect == "modern"
    assert table.kind == "chest"
    assert table.pools[0].weight_total == 8.0


def test_legacy_dialect_uses_conditions_and_functions():
    doc = {
        "pools": [
            {
                "rolls": 1,
                "conditions": [{"condition": "minecraft:survives_explosion"}],
                "entries": [
                    {
                        "type": "minecraft:item",
                        "name": "minecraft:dirt",
                        "functions": [{"function": "minecraft:set_count", "count": 2}],
                    }
                ],
            }
        ]
    }
    table = normalize_table(doc, "minecraft:blocks/dirt")
    assert table.dialect == "legacy"
    assert table.pools[0].conditions[0]["type"] == "survives_explosion"
    entry = table.pools[0].entries[0]
    assert entry.functions[0]["function"] == "set_count"
    assert entry.functions[0]["count"] == 2


def test_modifier_key_is_normalized_like_functions():
    doc = {
        "pools": [
            {
                "entries": [
                    {
                        "type": "minecraft:item",
                        "name": "minecraft:apple",
                        "modifier": {"function": "minecraft:furnace_smelt"},
                    }
                ]
            }
        ]
    }
    table = normalize_table(doc, "minecraft:t")
    assert table.pools[0].entries[0].functions == ({"function": "furnace_smelt"},)


def test_empty_table_with_only_type_is_legal():
    table = normalize_table({"type": "minecraft:block"}, "minecraft:t")
    assert table.pools == ()
    assert table.missing == ()


def test_flatten_marks_container_groups():
    doc = {
        "pools": [
            {
                "entries": [
                    {
                        "type": "minecraft:alternatives",
                        "children": [
                            {"type": "minecraft:item", "name": "minecraft:a"},
                            {"type": "minecraft:item", "name": "minecraft:b"},
                        ],
                    }
                ]
            }
        ]
    }
    table = normalize_table(doc, "minecraft:t")
    payload = fact_payload(table)
    rows = payload["pools"][0]["entries"]
    assert rows[0]["kind"] == "alternatives"
    assert rows[0]["group_id"] == "p0e0"
    assert rows[1]["group_id"] == "p0e0"
    assert rows[1]["group_kind"] == "alternatives"


def test_weight_only_present_when_declared():
    doc = {
        "pools": [
            {
                "entries": [
                    {"type": "minecraft:item", "name": "minecraft:a"},
                    {"type": "minecraft:item", "name": "minecraft:b", "weight": 1},
                ]
            }
        ]
    }
    payload = fact_payload(normalize_table(doc, "minecraft:t"))
    rows = payload["pools"][0]["entries"]
    assert "weight" not in rows[0]
    assert rows[1]["weight"] == 1


def test_unknown_entry_kind_goes_to_missing():
    doc = {"pools": [{"entries": [{"type": "minecraft:not_a_kind"}]}]}
    table = normalize_table(doc, "minecraft:t")
    entry = table.pools[0].entries[0]
    assert any("not_a_kind" in message for message in entry.missing)


def test_table_id_from_file_both_directories():
    assert (
        table_id_from_file("data/minecraft/loot_table/chests/abandoned_mineshaft.json")
        == "minecraft:chests/abandoned_mineshaft"
    )
    assert (
        table_id_from_file("data/minecraft/loot_tables/blocks/stone.json")
        == "minecraft:blocks/stone"
    )


def test_walk_entry_flattens_single_node():
    rows, missing = walk_entry({"type": "minecraft:item", "name": "minecraft:x"})
    assert missing == []
    assert rows[0]["name"] == "minecraft:x"
    # 非容器条目、且不在任何分组里时没有 group_id
    assert "group_id" not in rows[0]


def _inline_table_doc() -> dict:
    return {
        "pools": [
            {
                "entries": [
                    {
                        "type": "minecraft:loot_table",
                        "value": {
                            "pools": [
                                {
                                    "rolls": 1,
                                    "entries": [
                                        {"type": "minecraft:item", "name": "minecraft:chainmail_helmet"}
                                    ],
                                }
                            ]
                        },
                    }
                ]
            }
        ]
    }


def test_inline_table_entries_are_flattened():
    """`value` 是表对象时没有表 id，产物必须就地摊开。"""
    payload = fact_payload(normalize_table(_inline_table_doc(), "minecraft:t"))
    rows = payload["pools"][0]["entries"]
    assert [row["kind"] for row in rows] == ["loot_table", "item"]
    assert rows[1]["name"] == "minecraft:chainmail_helmet"
    assert rows[1]["group_id"] == "p0e0"
    assert rows[1]["group_kind"] == "inline_table"


def test_inline_table_parent_keeps_no_value_copy():
    """父行不再保留整张子表副本，改用 `inline` 标记表明已摊平。"""
    payload = fact_payload(normalize_table(_inline_table_doc(), "minecraft:t"))
    parent = payload["pools"][0]["entries"][0]
    assert parent["extra"] == {"inline": True}
