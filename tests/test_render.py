from __future__ import annotations

import json

from teachgraph.compiler import CompiledGuide, compile_spec
from teachgraph.model import (
    GameInfo,
    GameSpec,
    PlayerRange,
    Rule,
    Section,
    Term,
    WalkthroughStep,
)
from teachgraph.render import ARTIFACT_NAMES, render_artifacts


def compiled_example() -> CompiledGuide:
    spec = GameSpec(
        1,
        GameInfo(
            "Lantern <script>alert(1)</script> Ferry",
            "Carry cargo & return safely.",
            PlayerRange(2, 4),
            25,
        ),
        (
            Section("goal", "Goal", 10),
            Section("turn", "Take a Turn", 20),
        ),
        (
            Term("harbor", "Harbor", "A marked <destination> on the map."),
            Term("coin", "Coin", "A token used to pay fares."),
        ),
        (
            Rule(
                "deliver",
                "Deliver cargo",
                "Move one crate to a harbor.",
                "turn",
                "core",
                20,
                ("pay",),
                (),
                ("harbor",),
                "Deliver one crate.",
            ),
            Rule(
                "objective",
                "Earn the most reputation",
                "Complete deliveries before the final round.",
                "goal",
                "core",
                10,
                (),
                ("harbor",),
                ("harbor",),
                "Most reputation wins.",
            ),
            Rule(
                "pay",
                "Pay the fare",
                "Return one coin to the supply.",
                "turn",
                "core",
                10,
                ("objective",),
                ("coin",),
                ("coin",),
                "Pay one coin, then move.",
            ),
            Rule(
                "festival",
                "Festival bonus",
                "Gain one reputation for a festival harbor.",
                "turn",
                "optional",
                30,
                ("deliver",),
                (),
                ("harbor",),
                "Festival harbors grant +1.",
            ),
        ),
        (
            WalkthroughStep(
                "Pay and deliver",
                "Spend a coin, move, and place the crate.",
                ("pay", "deliver"),
            ),
        ),
    )
    result = compile_spec(spec, "standard")
    assert result.guide is not None, result.diagnostics
    return result.guide


def test_render_emits_exact_documented_artifacts() -> None:
    artifacts = render_artifacts(compiled_example())

    assert tuple(artifacts) == ARTIFACT_NAMES
    assert all(content.endswith("\n") for content in artifacts.values())


def test_teacher_guide_preserves_compiled_order_and_walkthrough() -> None:
    guide = render_artifacts(compiled_example())["teacher-guide.md"]

    assert guide.index("Earn the most reputation") < guide.index("Pay the fare")
    assert guide.index("Pay the fare") < guide.index("Deliver cargo")
    assert guide.index("Deliver cargo") < guide.index("Festival bonus")
    assert "## First-round walkthrough" in guide
    assert "Spend a coin, move, and place the crate." in guide
    assert "**Introduce:** **Coin** — A token used to pay fares." in guide


def test_player_aid_contains_selected_reminders_and_glossary() -> None:
    aid = render_artifacts(compiled_example())["player-aid.md"]

    assert "Pay one coin, then move." in aid
    assert "Festival harbors grant +1." in aid
    assert "## Quick glossary" in aid
    assert "**Harbor:** A marked &lt;destination&gt; on the map." in aid
    assert "Spend a coin, move, and place the crate." not in aid


def test_html_escapes_all_author_controlled_markup_and_has_no_javascript() -> None:
    html = render_artifacts(compiled_example())["guide.html"]

    assert "Lantern &lt;script&gt;alert(1)&lt;/script&gt; Ferry" in html
    assert "A marked &lt;destination&gt; on the map." in html
    assert "<script" not in html.lower()
    assert "javascript:" not in html.lower()
    assert '<ol class="teaching-steps">' in html
    assert '<li value="1">' not in html
    assert html.count("<li") == 5


def test_manifest_is_machine_readable_and_deterministic() -> None:
    first = render_artifacts(compiled_example())
    second = render_artifacts(compiled_example())
    manifest = json.loads(first["manifest.json"])

    assert first == second
    assert manifest == {
        "artifacts": list(ARTIFACT_NAMES),
        "compiler": {"name": "teachgraph", "version": "0.1.0"},
        "game": {"title": "Lantern <script>alert(1)</script> Ferry"},
        "profile": "standard",
        "rule_order": ["objective", "pay", "deliver", "festival"],
        "schema_version": 1,
    }
