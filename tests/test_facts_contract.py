"""Minimal fact-row shape contract."""

from __future__ import annotations

import json

import pytest

from datapack_canon.contracts.facts import (
    FactRowError,
    is_fact_row,
    iter_rows,
    require_fact_row,
)


def test_accepts_minimal_row():
    row = {"kind": "tag", "payload": {"tag": "minecraft:a"}, "prov": {"file": "x"}}
    assert require_fact_row(row) is row
    assert is_fact_row(row)
    assert is_fact_row({"payload": {}})


def test_rejects_missing_payload():
    with pytest.raises(FactRowError):
        require_fact_row({"kind": "tag"})
    with pytest.raises(FactRowError):
        require_fact_row({"payload": None})


def test_rejects_non_object_payload_and_row():
    with pytest.raises(FactRowError):
        require_fact_row({"payload": []})
    with pytest.raises(FactRowError):
        require_fact_row([1, 2])
    assert not is_fact_row("text")


def test_optional_keys_must_have_the_right_type():
    with pytest.raises(FactRowError):
        require_fact_row({"payload": {}, "kind": 3})
    with pytest.raises(FactRowError):
        require_fact_row({"payload": {}, "status": None})
    with pytest.raises(FactRowError):
        require_fact_row({"payload": {}, "prov": []})
    with pytest.raises(FactRowError):
        require_fact_row({"payload": {}, "missing": "x"})


def test_iter_rows_raises_on_bad_line(tmp_path):
    path = tmp_path / "facts.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps({"payload": {"a": 1}}),
                json.dumps({"kind": "tag"}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    with pytest.raises(FactRowError) as info:
        list(iter_rows(path))
    assert ":2:" in str(info.value)


def test_iter_rows_skips_bad_line_when_asked(tmp_path):
    path = tmp_path / "facts.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps({"payload": {"a": 1}}),
                "{not json}",
                json.dumps({"kind": "x"}),
                "",
                json.dumps({"payload": {"b": 2}}),
            ]
        ),
        encoding="utf-8",
    )
    rows = list(iter_rows(path, on_error="skip"))
    assert [row["payload"] for row in rows] == [{"a": 1}, {"b": 2}]


def test_iter_rows_rejects_unknown_policy(tmp_path):
    path = tmp_path / "facts.jsonl"
    path.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        list(iter_rows(path, on_error="ignore"))
