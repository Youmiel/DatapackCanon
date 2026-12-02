"""Recipe normalization: both dialects, slot discovery, typed IR."""

from __future__ import annotations

from datapack_canon.pack.recipe import ingredient_slots, normalize_recipe, parse_ingredient
from datapack_canon.pack.recipe.ir import RecipeIR


def test_modern_recipe_shape():
    payload, missing = normalize_recipe(
        {
            "type": "minecraft:crafting_shapeless",
            "ingredients": ["minecraft:copper_block", "minecraft:honeycomb"],
            "result": {"id": "minecraft:waxed_copper_block", "count": 1},
        }
    )
    assert missing == []
    assert payload["serializer"] == "minecraft:crafting_shapeless"
    assert payload["result"] == {"id": "minecraft:waxed_copper_block", "count": 1}
    assert len(payload["ingredients"]) == 2


def test_legacy_recipe_shape():
    payload, missing = normalize_recipe(
        {
            "type": "minecraft:crafting_shapeless",
            "ingredients": [{"item": "minecraft:raw_iron"}],
            "result": "minecraft:iron_ingot",
        }
    )
    assert missing == []
    assert payload["result"] == {"id": "minecraft:iron_ingot", "count": 1}
    assert payload["ingredients"][0]["items"] == ["minecraft:raw_iron"]


def test_ingredients_array_elements_are_separate_slots():
    payload, _ = normalize_recipe(
        {
            "type": "minecraft:crafting_shapeless",
            "ingredients": ["minecraft:copper_block", "minecraft:honeycomb"],
            "result": "minecraft:waxed_copper_block",
        }
    )
    assert len(payload["ingredients"]) == 2


def test_single_slot_multi_choice():
    payload, _ = normalize_recipe(
        {
            "type": "minecraft:crafting_shapeless",
            "ingredients": [["minecraft:a", "minecraft:b"]],
            "result": "minecraft:c",
        }
    )
    assert len(payload["ingredients"]) == 1
    assert payload["ingredients"][0]["items"] == ["minecraft:a", "minecraft:b"]


def test_pattern_id_vs_pattern_rows():
    payload, _ = normalize_recipe(
        {"type": "minecraft:smithing_trim", "pattern": "minecraft:sentry", "result": {}}
    )
    assert payload["pattern_id"] == "minecraft:sentry"
    assert payload["result"]["derived_from_input"] is True

    payload, _ = normalize_recipe(
        {"type": "minecraft:crafting_shaped", "pattern": ["##", "##"], "key": {}, "result": "x"}
    )
    assert payload["pattern"] == ["##", "##"]


def test_shapeless_three_by_three_needs_table():
    payload, _ = normalize_recipe(
        {"type": "minecraft:crafting_shaped", "pattern": ["###", "###", "###"], "result": "x"}
    )
    ir = RecipeIR.from_payload(payload)
    assert ir.station == "minecraft:crafting_table"


def test_small_recipe_needs_no_table():
    payload, _ = normalize_recipe(
        {"type": "minecraft:crafting_shaped", "pattern": ["##", "##"], "result": "x"}
    )
    ir = RecipeIR.from_payload(payload)
    assert ir.station is None


def test_special_recipe_collects_semantic_slots():
    payload, _ = normalize_recipe(
        {
            "type": "minecraft:crafting_special_firework_rocket",
            "result": "minecraft:firework_rocket",
            "fuel": "minecraft:gunpowder",
            "shell": "minecraft:paper",
        }
    )
    names = set(payload["extra"])
    assert {"fuel", "shell"} <= names


def test_ir_slot_choices_matches_named_slots():
    payload, _ = normalize_recipe(
        {
            "type": "minecraft:smithing_transform",
            "template": "minecraft:a",
            "base": "minecraft:b",
            "addition": "minecraft:c",
            "result": "minecraft:d",
        }
    )
    ir = RecipeIR.from_payload(payload)
    assert ir.slot_choices() == [["minecraft:a"], ["minecraft:b"], ["minecraft:c"]]


def test_ir_reports_unparsed_keys():
    payload = {"serializer": "minecraft:x", "result": "minecraft:y", "surprise": 1}
    ir = RecipeIR.from_payload(payload)
    assert "surprise" in ir.unparsed


def test_parse_ingredient_variants():
    assert parse_ingredient("minecraft:a") == {"items": ["minecraft:a"], "tags": []}
    assert parse_ingredient({"tag": "minecraft:b"}) == {"items": [], "tags": ["minecraft:b"]}
    assert parse_ingredient([{"item": "minecraft:a"}, "minecraft:b"]) == {
        "items": ["minecraft:a", "minecraft:b"],
        "tags": [],
    }
    assert parse_ingredient({"neither": 1}) is None


def test_ingredient_slots_finds_by_shape():
    payload = {
        "ingredients": [{"items": ["minecraft:a"], "tags": []}],
        "extra": {"base": {"items": ["minecraft:b"], "tags": ["minecraft:c"]}},
        "result": {"items": ["minecraft:ignored"], "tags": []},
    }
    slots = ingredient_slots(payload)
    assert ["minecraft:a"] in slots
    assert ["minecraft:b", "#minecraft:c"] in slots
    assert all("minecraft:ignored" not in slot for slot in slots)
