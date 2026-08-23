"""Validate untrusted JSON and construct immutable TeachGraph models."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from teachgraph.diagnostics import Diagnostic
from teachgraph.model import (
    GameInfo,
    GameSpec,
    PlayerRange,
    Rule,
    Section,
    Term,
    Tier,
    WalkthroughStep,
)

MAX_INPUT_BYTES = 2 * 1024 * 1024
_ID_PATTERN = re.compile(r"[a-z][a-z0-9_]*\Z")
_TIERS = {"core", "optional", "advanced"}


@dataclass(frozen=True, slots=True)
class ParseResult:
    spec: GameSpec | None
    diagnostics: tuple[Diagnostic, ...]


class _DuplicateKeyError(ValueError):
    def __init__(self, key: str) -> None:
        self.key = key
        super().__init__(key)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError(key)
        result[key] = value
    return result


class _Reader:
    def __init__(self) -> None:
        self.diagnostics: list[Diagnostic] = []

    def error(self, code: str, path: str, message: str) -> None:
        self.diagnostics.append(Diagnostic("ERROR", code, path, message))

    def mapping(
        self,
        value: object,
        path: str,
        required: tuple[str, ...],
        optional: tuple[str, ...] = (),
    ) -> dict[str, object] | None:
        if not isinstance(value, dict):
            self.error("E_TYPE", path, "Expected an object.")
            return None
        obj = cast(dict[str, object], value)
        allowed = set(required) | set(optional)
        for key in sorted(obj.keys() - allowed):
            self.error("E_UNKNOWN_FIELD", f"{path}.{key}", f"Unknown field '{key}'.")
        for key in required:
            if key not in obj:
                self.error("E_REQUIRED", f"{path}.{key}", f"Required field '{key}' is missing.")
        return obj

    def array(self, obj: dict[str, object], key: str, path: str) -> list[object] | None:
        value = obj.get(key)
        if value is None and key not in obj:
            return None
        if not isinstance(value, list):
            self.error("E_TYPE", f"{path}.{key}", "Expected an array.")
            return None
        return cast(list[object], value)

    def string(
        self, obj: dict[str, object], key: str, path: str, *, optional: bool = False
    ) -> str | None:
        if key not in obj:
            return None
        value = obj[key]
        if not isinstance(value, str):
            self.error("E_TYPE", f"{path}.{key}", "Expected a string.")
            return None
        if not value.strip():
            self.error("E_VALUE", f"{path}.{key}", "Expected a non-empty string.")
            return None
        if optional and value == "":
            return None
        return value

    def identifier(self, obj: dict[str, object], key: str, path: str) -> str | None:
        value = self.string(obj, key, path)
        if value is not None and _ID_PATTERN.fullmatch(value) is None:
            self.error(
                "E_ID",
                f"{path}.{key}",
                "Expected an ID matching [a-z][a-z0-9_]*.",
            )
            return None
        return value

    def integer(self, obj: dict[str, object], key: str, path: str, *, positive: bool) -> int | None:
        if key not in obj:
            return None
        value = obj[key]
        if not isinstance(value, int) or isinstance(value, bool):
            expectation = "a positive integer" if positive else "an integer"
            self.error("E_VALUE", f"{path}.{key}", f"Expected {expectation}.")
            return None
        if positive and value <= 0:
            self.error("E_VALUE", f"{path}.{key}", "Expected a positive integer.")
            return None
        return value

    def identifiers(self, obj: dict[str, object], key: str, path: str) -> tuple[str, ...] | None:
        values = self.array(obj, key, path)
        if values is None:
            return None
        result: list[str] = []
        for index, value in enumerate(values):
            item_path = f"{path}.{key}[{index}]"
            if not isinstance(value, str):
                self.error("E_TYPE", item_path, "Expected a string ID.")
            elif _ID_PATTERN.fullmatch(value) is None:
                self.error("E_ID", item_path, "Expected an ID matching [a-z][a-z0-9_]*.")
            elif value in result:
                self.error("E_VALUE", item_path, f"Duplicate ID '{value}' in this array.")
            else:
                result.append(value)
        return tuple(result)


def _parse_game(reader: _Reader, value: object) -> GameInfo | None:
    path = "$.game"
    obj = reader.mapping(
        value,
        path,
        ("title", "tagline", "players", "play_time_minutes"),
    )
    if obj is None:
        return None
    title = reader.string(obj, "title", path)
    tagline = reader.string(obj, "tagline", path)
    play_time = reader.integer(obj, "play_time_minutes", path, positive=True)
    players_value = obj.get("players")
    players_obj = reader.mapping(players_value, f"{path}.players", ("min", "max"))
    players: PlayerRange | None = None
    if players_obj is not None:
        minimum = reader.integer(players_obj, "min", f"{path}.players", positive=True)
        maximum = reader.integer(players_obj, "max", f"{path}.players", positive=True)
        if minimum is not None and maximum is not None:
            if minimum > maximum:
                reader.error(
                    "E_VALUE",
                    f"{path}.players",
                    "Minimum players cannot exceed maximum players.",
                )
            else:
                players = PlayerRange(minimum, maximum)
    if title is None or tagline is None or players is None or play_time is None:
        return None
    return GameInfo(title, tagline, players, play_time)


def _parse_sections(reader: _Reader, values: list[object] | None) -> tuple[Section, ...]:
    result: list[Section] = []
    for index, value in enumerate(values or []):
        path = f"$.sections[{index}]"
        obj = reader.mapping(value, path, ("id", "title", "order"))
        if obj is None:
            continue
        identifier = reader.identifier(obj, "id", path)
        title = reader.string(obj, "title", path)
        order = reader.integer(obj, "order", path, positive=False)
        if identifier is not None and title is not None and order is not None:
            result.append(Section(identifier, title, order))
    return tuple(result)


def _parse_terms(reader: _Reader, values: list[object] | None) -> tuple[Term, ...]:
    result: list[Term] = []
    for index, value in enumerate(values or []):
        path = f"$.terms[{index}]"
        obj = reader.mapping(value, path, ("id", "label", "definition"))
        if obj is None:
            continue
        identifier = reader.identifier(obj, "id", path)
        label = reader.string(obj, "label", path)
        definition = reader.string(obj, "definition", path)
        if identifier is not None and label is not None and definition is not None:
            result.append(Term(identifier, label, definition))
    return tuple(result)


def _parse_rules(reader: _Reader, values: list[object] | None) -> tuple[Rule, ...]:
    result: list[Rule] = []
    required = (
        "id",
        "title",
        "explanation",
        "section",
        "tier",
        "order",
        "requires",
        "introduces",
        "uses",
    )
    for index, value in enumerate(values or []):
        path = f"$.rules[{index}]"
        obj = reader.mapping(value, path, required, ("reminder",))
        if obj is None:
            continue
        identifier = reader.identifier(obj, "id", path)
        title = reader.string(obj, "title", path)
        explanation = reader.string(obj, "explanation", path)
        section = reader.identifier(obj, "section", path)
        tier_value = reader.string(obj, "tier", path)
        tier: Tier | None = None
        if tier_value is not None:
            if tier_value not in _TIERS:
                reader.error(
                    "E_VALUE",
                    f"{path}.tier",
                    "Expected one of: core, optional, advanced.",
                )
            else:
                tier = cast(Tier, tier_value)
        order = reader.integer(obj, "order", path, positive=False)
        requires = reader.identifiers(obj, "requires", path)
        introduces = reader.identifiers(obj, "introduces", path)
        uses = reader.identifiers(obj, "uses", path)
        reminder = reader.string(obj, "reminder", path, optional=True)
        if all(
            item is not None
            for item in (
                identifier,
                title,
                explanation,
                section,
                tier,
                order,
                requires,
                introduces,
                uses,
            )
        ):
            result.append(
                Rule(
                    cast(str, identifier),
                    cast(str, title),
                    cast(str, explanation),
                    cast(str, section),
                    cast(Tier, tier),
                    cast(int, order),
                    cast(tuple[str, ...], requires),
                    cast(tuple[str, ...], introduces),
                    cast(tuple[str, ...], uses),
                    reminder,
                )
            )
    return tuple(result)


def _parse_walkthrough(reader: _Reader, values: list[object] | None) -> tuple[WalkthroughStep, ...]:
    result: list[WalkthroughStep] = []
    for index, value in enumerate(values or []):
        path = f"$.walkthrough[{index}]"
        obj = reader.mapping(value, path, ("title", "instruction", "rules"))
        if obj is None:
            continue
        title = reader.string(obj, "title", path)
        instruction = reader.string(obj, "instruction", path)
        rules = reader.identifiers(obj, "rules", path)
        if title is not None and instruction is not None and rules is not None:
            result.append(WalkthroughStep(title, instruction, rules))
    return tuple(result)


def parse_spec_text(text: str) -> ParseResult:
    """Parse already-decoded JSON text and validate the schema boundary."""

    try:
        value = json.loads(text, object_pairs_hook=_unique_object)
    except _DuplicateKeyError as error:
        diagnostic = Diagnostic(
            "ERROR", "E_DUPLICATE_KEY", "$", f"Duplicate JSON key '{error.key}'."
        )
        return ParseResult(None, (diagnostic,))
    except json.JSONDecodeError as error:
        diagnostic = Diagnostic(
            "ERROR",
            "E_JSON_SYNTAX",
            "$",
            f"Invalid JSON at line {error.lineno}, column {error.colno}.",
        )
        return ParseResult(None, (diagnostic,))

    reader = _Reader()
    root = reader.mapping(
        value,
        "$",
        ("schema_version", "game", "sections", "terms", "rules", "walkthrough"),
    )
    if root is None:
        return ParseResult(None, tuple(reader.diagnostics))

    schema_version = reader.integer(root, "schema_version", "$", positive=True)
    if schema_version is not None and schema_version != 1:
        reader.error("E_VALUE", "$.schema_version", "Only schema_version 1 is supported.")

    game = _parse_game(reader, root.get("game"))
    sections = _parse_sections(reader, reader.array(root, "sections", "$"))
    terms = _parse_terms(reader, reader.array(root, "terms", "$"))
    rules = _parse_rules(reader, reader.array(root, "rules", "$"))
    walkthrough = _parse_walkthrough(reader, reader.array(root, "walkthrough", "$"))

    if reader.diagnostics or schema_version != 1 or game is None:
        return ParseResult(None, tuple(reader.diagnostics))
    return ParseResult(
        GameSpec(schema_version, game, sections, terms, rules, walkthrough),
        (),
    )


def load_spec(path: Path) -> ParseResult:
    """Read one UTF-8 JSON file with a bounded input size."""

    try:
        size = path.stat().st_size
    except OSError:
        return ParseResult(
            None,
            (Diagnostic("ERROR", "E_INPUT_IO", "$", f"Could not read '{path}'."),),
        )
    if size > MAX_INPUT_BYTES:
        return ParseResult(
            None,
            (
                Diagnostic(
                    "ERROR",
                    "E_INPUT_TOO_LARGE",
                    "$",
                    f"Input exceeds the {MAX_INPUT_BYTES}-byte limit.",
                ),
            ),
        )
    try:
        raw = path.read_bytes()
    except OSError:
        return ParseResult(
            None,
            (Diagnostic("ERROR", "E_INPUT_IO", "$", f"Could not read '{path}'."),),
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ParseResult(
            None,
            (Diagnostic("ERROR", "E_JSON_SYNTAX", "$", "Input must be UTF-8 JSON."),),
        )
    return parse_spec_text(text)
