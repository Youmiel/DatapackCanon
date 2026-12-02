"""SNBT reading and structure-template normalization."""

from __future__ import annotations

import pytest

from datapack_canon.nbt import SnbtError, parse_snbt
from datapack_canon.pack.template import LOOT_CONTAINERS, nbt_items, normalize_template, template_id_from_file


def test_parse_scalars_and_collections():
    assert parse_snbt("{a: 1, b: [1, 2], c: 'x'}") == {"a": 1, "b": [1, 2], "c": "x"}
    assert parse_snbt("{flag: true}") == {"flag": True}
    assert parse_snbt("{f: 1.5f}") == {"f": 1.5}
    assert parse_snbt("[I; 1, 2, 3]") == [1, 2, 3]


def test_parse_rejects_trailing_content():
    with pytest.raises(SnbtError):
        parse_snbt("{} extra")


def test_parse_rejects_unclosed_compound():
    with pytest.raises(SnbtError):
        parse_snbt("{a: 1")


def test_template_id_strips_data_prefix():
    assert template_id_from_file("data/minecraft/structure/a/b.snbt") == "a/b"
    assert template_id_from_file("structure/a/b.snbt") == "a/b"


def test_normalize_template_container_and_colors():
    doc = {
        "size": [3, 4, 3],
        "palette": ["minecraft:stone", "minecraft:chest"],
        "data": [
            {"pos": [0, 0, 0], "state": "minecraft:stone"},
            {
                "pos": [1, 0, 0],
                "state": "minecraft:chest",
                "nbt": {"id": "minecraft:chest", "LootTable": "minecraft:chests/a"},
            },
        ],
        "entities": [{"blockPos": [0, 1, 0], "nbt": {"id": "minecraft:zombie"}}],
    }
    payload, missing = normalize_template(doc, "a/b")
    assert missing == []
    assert payload["block_count"] == 2
    assert payload["containers"][0]["table"] == "minecraft:chests/a"
    assert payload["loot_tables"][0]["table"] == "minecraft:chests/a"
    assert payload["entities"][0]["id"] == "minecraft:zombie"


def test_container_without_table_is_kept():
    doc = {
        "palette": ["minecraft:barrel"],
        "data": [{"pos": [0, 0, 0], "state": "minecraft:barrel", "nbt": {"id": "minecraft:barrel"}}],
    }
    payload, _ = normalize_template(doc, "a/b")
    assert payload["container_count"] == 1
    assert payload["containers"][0]["table"] is None
    assert payload["loot_tables"] == []


def test_furnace_with_items_is_not_a_loot_container():
    doc = {
        "palette": ["minecraft:furnace"],
        "data": [
            {
                "pos": [0, 0, 0],
                "state": "minecraft:furnace",
                "nbt": {"id": "minecraft:furnace", "Items": [{"Slot": 0, "id": "minecraft:coal"}]},
            }
        ],
    }
    payload, _ = normalize_template(doc, "a/b")
    assert payload["container_count"] == 0
    assert payload["item_refs"][0]["id"] == "minecraft:coal"


def test_empty_palette_is_reported_not_hidden():
    doc = {"palette": [""], "data": [{"pos": [0, 0, 0], "state": ""}]}
    payload, _ = normalize_template(doc, "a/b")
    assert payload["blocks_unreadable"] is True
    assert payload["blocks"] == []


def test_data_marker_name_is_collected():
    doc = {
        "palette": ["minecraft:structure_block"],
        "data": [
            {
                "pos": [0, 0, 0],
                "state": "minecraft:structure_block",
                "nbt": {"id": "minecraft:structure_block", "metadata": "Chest"},
            }
        ],
    }
    payload, _ = normalize_template(doc, "a/b")
    assert payload["markers"] == ["Chest"]
    assert payload["marker_cells"] == 1


def test_loot_containers_excludes_furnace():
    assert "minecraft:chest" in LOOT_CONTAINERS
    assert "minecraft:furnace" not in LOOT_CONTAINERS


def test_nbt_items_ignores_block_entity_id():
    assert nbt_items({"id": "minecraft:decorated_pot"}) == []
    assert nbt_items({"Items": [{"Slot": 0, "id": "minecraft:coal"}]}) == [
        ("Items[0]", "minecraft:coal")
    ]
