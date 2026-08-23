from __future__ import annotations

from dataclasses import replace

from teachgraph.compiler import compile_spec
from teachgraph.model import (
    GameInfo,
    GameSpec,
    PlayerRange,
    Profile,
    Rule,
    Section,
    Term,
    Tier,
    WalkthroughStep,
)


def make_rule(
    identifier: str,
    *,
    section: str = "turn",
    tier: Tier = "core",
    order: int = 10,
    requires: tuple[str, ...] = (),
    introduces: tuple[str, ...] = (),
    uses: tuple[str, ...] = (),
    reminder: str | None = "Remember it.",
) -> Rule:
    return Rule(
        identifier,
        identifier.replace("_", " ").title(),
        f"Explain {identifier}.",
        section,
        tier,
        order,
        requires,
        introduces,
        uses,
        reminder,
    )


def make_spec(
    rules: tuple[Rule, ...],
    *,
    sections: tuple[Section, ...] | None = None,
    terms: tuple[Term, ...] = (),
    walkthrough: tuple[WalkthroughStep, ...] = (),
) -> GameSpec:
    return GameSpec(
        1,
        GameInfo("Tiny Harbor", "Move one crate.", PlayerRange(2, 3), 15),
        sections
        or (
            Section("concepts", "Concepts", 10),
            Section("turn", "Turn", 20),
            Section("end", "End", 30),
        ),
        terms,
        rules,
        walkthrough,
    )


def diagnostic_codes(result: object) -> list[str]:
    return [diagnostic.code for diagnostic in result.diagnostics]  # type: ignore[attr-defined]


def compile_ids(spec: GameSpec, profile: Profile = "complete") -> tuple[str, ...]:
    result = compile_spec(spec, profile)
    assert result.guide is not None, result.diagnostics
    return tuple(rule.id for rule in result.guide.ordered_rules)


def test_term_edges_and_explicit_edges_produce_stable_teaching_order() -> None:
    rules = (
        make_rule("use_coin", order=5, uses=("coin",)),
        make_rule("after_intro", order=10, requires=("intro_coin",)),
        make_rule(
            "intro_coin",
            section="concepts",
            order=99,
            introduces=("coin",),
            uses=("coin",),
        ),
    )
    spec = make_spec(rules, terms=(Term("coin", "Coin", "A payment token."),))

    assert compile_ids(spec) == ("intro_coin", "use_coin", "after_intro")


def test_profiles_are_dependency_closed_and_filter_tiers() -> None:
    rules = (
        make_rule("advanced", tier="advanced", requires=("optional",)),
        make_rule("core"),
        make_rule("optional", tier="optional", requires=("core",)),
    )
    spec = make_spec(rules)

    assert compile_ids(spec, "first-game") == ("core",)
    assert compile_ids(spec, "standard") == ("core", "optional")
    assert compile_ids(spec, "complete") == ("core", "optional", "advanced")


def test_duplicate_ids_fail_without_cascading_reference_errors() -> None:
    rules = (make_rule("same"), make_rule("same"))
    sections = (Section("turn", "Turn", 10), Section("turn", "Again", 20))
    terms = (Term("coin", "Coin", "One."), Term("coin", "Coin again", "Two."))

    result = compile_spec(make_spec(rules, sections=sections, terms=terms), "complete")

    assert result.guide is None
    assert diagnostic_codes(result) == [
        "E_DUPLICATE_ID",
        "E_DUPLICATE_ID",
        "E_DUPLICATE_ID",
    ]


def test_unknown_references_and_unintroduced_term_are_reported() -> None:
    rule = replace(
        make_rule("move", uses=("known", "ghost"), requires=("missing",)),
        section="missing_section",
    )
    spec = make_spec((rule,), terms=(Term("known", "Known", "Declared only."),))

    result = compile_spec(spec, "complete")

    assert result.guide is None
    assert set(diagnostic_codes(result)) == {
        "E_UNKNOWN_SECTION",
        "E_UNKNOWN_RULE",
        "E_UNKNOWN_TERM",
        "E_TERM_UNINTRODUCED",
    }


def test_multiple_introducers_and_tier_dependencies_are_rejected() -> None:
    rules = (
        make_rule("optional_intro", tier="optional", introduces=("coin",), uses=("coin",)),
        make_rule("second_intro", introduces=("coin",), uses=("coin",)),
        make_rule("core_use", uses=("coin",), requires=("optional_intro",)),
    )
    spec = make_spec(rules, terms=(Term("coin", "Coin", "A token."),))

    result = compile_spec(spec, "complete")

    assert result.guide is None
    assert "E_TERM_MULTI_INTRO" in diagnostic_codes(result)
    assert "E_TIER_DEPENDENCY" in diagnostic_codes(result)


def test_multiple_introducers_remain_an_error_when_term_is_unused() -> None:
    rules = (
        make_rule("first_intro", introduces=("coin",)),
        make_rule("second_intro", introduces=("coin",)),
    )
    spec = make_spec(rules, terms=(Term("coin", "Coin", "A token."),))

    result = compile_spec(spec, "complete")

    assert result.guide is None
    assert diagnostic_codes(result) == ["W_UNUSED_TERM", "E_TERM_MULTI_INTRO"]


def test_dependency_cycle_is_rejected() -> None:
    spec = make_spec(
        (
            make_rule("alpha", requires=("beta",)),
            make_rule("beta", requires=("alpha",)),
        )
    )

    result = compile_spec(spec, "complete")

    assert result.guide is None
    assert diagnostic_codes(result) == ["E_DEPENDENCY_CYCLE"]
    assert "alpha, beta" in result.diagnostics[0].message


def test_walkthrough_must_reference_known_core_rules() -> None:
    rules = (make_rule("core"), make_rule("optional", tier="optional"))
    walkthrough = (WalkthroughStep("Bad step", "Try both.", ("missing", "optional")),)

    result = compile_spec(make_spec(rules, walkthrough=walkthrough), "complete")

    assert result.guide is None
    assert diagnostic_codes(result) == ["E_UNKNOWN_RULE", "E_WALKTHROUGH_NON_CORE"]


def test_unused_terms_and_missing_reminders_are_warnings_not_build_blockers() -> None:
    rule = make_rule("move", reminder=None)
    spec = make_spec((rule,), terms=(Term("unused", "Unused", "Not referenced."),))

    result = compile_spec(spec, "complete")

    assert result.guide is not None
    assert diagnostic_codes(result) == ["W_UNUSED_TERM", "W_NO_REMINDER"]
