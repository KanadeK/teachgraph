from __future__ import annotations

import json
from pathlib import Path

from teachgraph.parser import MAX_INPUT_BYTES, load_spec, parse_spec_text


def valid_document() -> dict[str, object]:
    return {
        "schema_version": 1,
        "game": {
            "title": "Tiny Harbor",
            "tagline": "Move one crate.",
            "players": {"min": 2, "max": 3},
            "play_time_minutes": 15,
        },
        "sections": [{"id": "goal", "title": "Goal", "order": 10}],
        "terms": [{"id": "crate", "label": "Crate", "definition": "The cargo players move."}],
        "rules": [
            {
                "id": "deliver",
                "title": "Deliver a crate",
                "explanation": "Move the crate to the harbor.",
                "section": "goal",
                "tier": "core",
                "order": 10,
                "requires": [],
                "introduces": ["crate"],
                "uses": ["crate"],
                "reminder": "Deliver one crate.",
            }
        ],
        "walkthrough": [
            {
                "title": "Deliver",
                "instruction": "Move the crate token.",
                "rules": ["deliver"],
            }
        ],
    }


def codes(result: object) -> list[str]:
    return [diagnostic.code for diagnostic in result.diagnostics]  # type: ignore[attr-defined]


def test_parse_valid_document_into_immutable_model() -> None:
    result = parse_spec_text(json.dumps(valid_document()))

    assert result.diagnostics == ()
    assert result.spec is not None
    assert result.spec.game.title == "Tiny Harbor"
    assert result.spec.game.players.minimum == 2
    assert result.spec.rules[0].introduces == ("crate",)


def test_reject_duplicate_json_key_instead_of_overwriting() -> None:
    result = parse_spec_text('{"schema_version": 1, "schema_version": 1}')

    assert result.spec is None
    assert codes(result) == ["E_DUPLICATE_KEY"]
    assert str(result.diagnostics[0]) == (
        "ERROR E_DUPLICATE_KEY $: Duplicate JSON key 'schema_version'."
    )


def test_collect_structural_boundary_errors_without_cascades() -> None:
    document = valid_document()
    document["surprise"] = True
    game = document["game"]
    assert isinstance(game, dict)
    game["play_time_minutes"] = True
    sections = document["sections"]
    assert isinstance(sections, list)
    section = sections[0]
    assert isinstance(section, dict)
    section["id"] = "Not valid"
    rule = document["rules"]
    assert isinstance(rule, list)
    first_rule = rule[0]
    assert isinstance(first_rule, dict)
    del first_rule["title"]

    result = parse_spec_text(json.dumps(document))

    assert result.spec is None
    assert codes(result) == ["E_UNKNOWN_FIELD", "E_VALUE", "E_ID", "E_REQUIRED"]
    assert [diagnostic.path for diagnostic in result.diagnostics] == [
        "$.surprise",
        "$.game.play_time_minutes",
        "$.sections[0].id",
        "$.rules[0].title",
    ]


def test_reject_invalid_player_range_and_unknown_tier() -> None:
    document = valid_document()
    game = document["game"]
    assert isinstance(game, dict)
    players = game["players"]
    assert isinstance(players, dict)
    players["min"] = 5
    players["max"] = 2
    rules = document["rules"]
    assert isinstance(rules, list)
    rule = rules[0]
    assert isinstance(rule, dict)
    rule["tier"] = "legendary"

    result = parse_spec_text(json.dumps(document))

    assert result.spec is None
    assert codes(result) == ["E_VALUE", "E_VALUE"]
    assert result.diagnostics[0].path == "$.game.players"
    assert result.diagnostics[1].path == "$.rules[0].tier"


def test_load_spec_rejects_oversized_input_before_json_parsing(tmp_path: Path) -> None:
    source = tmp_path / "huge.json"
    source.write_bytes(b" " * (MAX_INPUT_BYTES + 1))

    result = load_spec(source)

    assert result.spec is None
    assert codes(result) == ["E_INPUT_TOO_LARGE"]


def test_load_spec_reports_missing_file(tmp_path: Path) -> None:
    result = load_spec(tmp_path / "missing.json")

    assert result.spec is None
    assert codes(result) == ["E_INPUT_IO"]


def test_reject_malformed_json_with_location() -> None:
    result = parse_spec_text('{"schema_version": 1,}')

    assert result.spec is None
    assert codes(result) == ["E_JSON_SYNTAX"]
    assert "line 1" in result.diagnostics[0].message


def test_reject_non_object_root_without_cascading_errors() -> None:
    result = parse_spec_text("[]")

    assert result.spec is None
    assert codes(result) == ["E_TYPE"]
    assert result.diagnostics[0].path == "$"


def test_missing_nested_object_reports_required_field_without_type_cascade() -> None:
    document = valid_document()
    del document["game"]

    result = parse_spec_text(json.dumps(document))

    assert result.spec is None
    assert codes(result) == ["E_REQUIRED"]
    assert result.diagnostics[0].path == "$.game"


def test_load_spec_rejects_non_utf8_json(tmp_path: Path) -> None:
    source = tmp_path / "not-utf8.json"
    source.write_bytes(b"\xff\xfe")

    result = load_spec(source)

    assert result.spec is None
    assert codes(result) == ["E_JSON_SYNTAX"]


def test_reject_duplicate_and_non_string_ids_inside_reference_array() -> None:
    document = valid_document()
    rules = document["rules"]
    assert isinstance(rules, list)
    rule = rules[0]
    assert isinstance(rule, dict)
    rule["requires"] = ["deliver", 4, "deliver"]

    result = parse_spec_text(json.dumps(document))

    assert result.spec is None
    assert codes(result) == ["E_TYPE", "E_VALUE"]
