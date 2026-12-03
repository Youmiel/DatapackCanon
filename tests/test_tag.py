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


def test_expand_does_not_recurse_into_plain_names():
    """裸名一律当实体，即使它恰好也是本注册表里的标签名。

    真实数据里「方块/物品名」与「标签名」大量撞车（`terracotta`、`sand`、
    `anvil`、`ice`…）。按名字递归会把标签里的同名**实体**当成自引用吃掉：
    `tags/block/terracotta` 里的 `minecraft:terracotta` 是方块，不是标签。
    """
    table = TagTable(
        [
            TagRow(registry="minecraft:block", tag="minecraft:terracotta", members=("minecraft:terracotta", "minecraft:white_terracotta")),
            TagRow(registry="minecraft:block", tag="minecraft:mineable/pickaxe", members=("minecraft:terracotta",)),
        ]
    )
    assert table.expand("minecraft:block", "minecraft:terracotta") == (
        "minecraft:terracotta",
        "minecraft:white_terracotta",
    )
    assert table.expand("minecraft:block", "minecraft:mineable/pickaxe") == ("minecraft:terracotta",)


def test_expand_nested_reference_shares_a_name_with_an_entity():
    """`#` 前缀才是递归的判据：同名时 `#terracotta` 指标签、裸名指方块。"""
    table = TagTable(
        [
            TagRow(registry="minecraft:block", tag="minecraft:terracotta", members=("minecraft:terracotta",)),
            TagRow(registry="minecraft:block", tag="outer", members=("#minecraft:terracotta", "minecraft:terracotta")),
        ]
    )
    assert table.expand("minecraft:block", "outer") == ("minecraft:terracotta",)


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
