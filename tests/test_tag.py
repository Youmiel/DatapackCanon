"""Tag row normalization and recursive expansion."""

from __future__ import annotations

from datapack_canon.pack.tag import MAX_DEPTH, TagRow, TagTable, normalize_row


def test_normalize_row_keeps_member_order():
    row = normalize_row(
        {
            "registry": "minecraft:item",
            "tag": "minecraft:planks",
            "values": ["#minecraft:logs", "minecraft:stick"],
            "nested": ["minecraft:rare"],
        }
    )
    assert row == TagRow(
        registry="minecraft:item",
        tag="minecraft:planks",
        members=("#minecraft:logs", "minecraft:stick", "#minecraft:rare"),
    )


def test_normalize_row_accepts_id_objects_and_missing_fields():
    row = normalize_row(
        {
            "registry": "minecraft:block",
            "tag": "minecraft:x",
            "values": [{"id": "minecraft:stone"}, {"nope": 1}, 7],
        }
    )
    assert row == TagRow(registry="minecraft:block", tag="minecraft:x", members=("minecraft:stone",))
    assert normalize_row({"tag": "minecraft:x"}) is None
    assert normalize_row({"registry": "minecraft:item"}) is None
    assert normalize_row(None) is None


def test_expand_is_recursive_ordered_and_deduplicated():
    table = TagTable(
        [
            TagRow(registry="minecraft:item", tag="a", members=("#b", "minecraft:one")),
            TagRow(
                registry="minecraft:item",
                tag="b",
                members=("minecraft:two", "minecraft:one"),
            ),
        ]
    )
    assert table.expand("minecraft:item", "a") == ("minecraft:two", "minecraft:one")
    assert table.members("minecraft:item", "a") == ("#b", "minecraft:one")


def test_expand_follows_plain_tag_ids_too():
    """1.21 前的写法可能直接写标签 id，不带 `#`。"""
    table = TagTable(
        [
            TagRow(registry="minecraft:item", tag="outer", members=("inner",)),
            TagRow(registry="minecraft:item", tag="inner", members=("minecraft:leaf",)),
        ]
    )
    assert table.expand("minecraft:item", "outer") == ("minecraft:leaf",)


def test_expand_is_cycle_safe_and_depth_bounded():
    table = TagTable(
        [
            TagRow(registry="minecraft:item", tag="a", members=("#b",)),
            TagRow(registry="minecraft:item", tag="b", members=("#a",)),
        ]
    )
    assert table.expand("minecraft:item", "a") == ()

    deep = TagTable(
        [
            TagRow(registry="minecraft:item", tag=f"t{i}", members=(f"#t{i + 1}",))
            for i in range(MAX_DEPTH + 5)
        ]
    )
    assert deep.expand("minecraft:item", "t0") == ()


def test_length_counts_tags_across_registries():
    table = TagTable(
        [
            TagRow(registry="minecraft:item", tag="a"),
            TagRow(registry="minecraft:block", tag="b"),
        ]
    )
    assert len(table) == 2
    assert set(table.registries()) == {"minecraft:item", "minecraft:block"}
