"""Validate rule relationships and derive deterministic teaching order."""

from __future__ import annotations

import heapq
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from teachgraph.diagnostics import Diagnostic
from teachgraph.model import GameSpec, Profile, Rule

_TIER_RANK = {"core": 0, "optional": 1, "advanced": 2}
_PROFILE_RANK: dict[Profile, int] = {
    "first-game": 0,
    "standard": 1,
    "complete": 2,
}


@dataclass(frozen=True, slots=True)
class CompiledGuide:
    spec: GameSpec
    profile: Profile
    ordered_rules: tuple[Rule, ...]


@dataclass(frozen=True, slots=True)
class CompilationResult:
    guide: CompiledGuide | None
    diagnostics: tuple[Diagnostic, ...]


def _duplicates(items: Iterable[tuple[str, int]], collection: str) -> list[Diagnostic]:
    seen: set[str] = set()
    diagnostics: list[Diagnostic] = []
    for identifier, index in items:
        if identifier in seen:
            diagnostics.append(
                Diagnostic(
                    "ERROR",
                    "E_DUPLICATE_ID",
                    f"$.{collection}[{index}].id",
                    f"Duplicate {collection[:-1]} ID '{identifier}'.",
                )
            )
        seen.add(identifier)
    return diagnostics


def _topological_ids(
    rule_ids: set[str],
    edges: dict[str, set[str]],
    sort_key: Callable[[str], tuple[int, int, str]],
) -> tuple[tuple[str, ...] | None, tuple[str, ...]]:
    indegree: dict[str, int] = dict.fromkeys(rule_ids, 0)
    for source in rule_ids:
        for target in edges[source]:
            if target in rule_ids:
                indegree[target] += 1

    ready = [
        (sort_key(identifier), identifier) for identifier, degree in indegree.items() if degree == 0
    ]
    heapq.heapify(ready)
    ordered: list[str] = []
    while ready:
        _, source = heapq.heappop(ready)
        ordered.append(source)
        for target in edges[source]:
            if target not in rule_ids:
                continue
            indegree[target] -= 1
            if indegree[target] == 0:
                heapq.heappush(ready, (sort_key(target), target))

    if len(ordered) != len(rule_ids):
        cyclic = tuple(sorted(identifier for identifier, degree in indegree.items() if degree > 0))
        return None, cyclic
    return tuple(ordered), ()


def compile_spec(spec: GameSpec, profile: Profile) -> CompilationResult:
    """Validate graph semantics and compile one dependency-closed profile."""

    diagnostics: list[Diagnostic] = []
    diagnostics.extend(
        _duplicates(((item.id, i) for i, item in enumerate(spec.sections)), "sections")
    )
    diagnostics.extend(_duplicates(((item.id, i) for i, item in enumerate(spec.terms)), "terms"))
    diagnostics.extend(_duplicates(((item.id, i) for i, item in enumerate(spec.rules)), "rules"))
    if diagnostics:
        return CompilationResult(None, tuple(diagnostics))

    sections = {section.id: section for section in spec.sections}
    terms = {term.id: term for term in spec.terms}
    rules = {rule.id: rule for rule in spec.rules}
    rule_indexes = {rule.id: index for index, rule in enumerate(spec.rules)}

    if not sections:
        diagnostics.append(
            Diagnostic("ERROR", "E_VALUE", "$.sections", "At least one section is required.")
        )
    if not rules:
        diagnostics.append(
            Diagnostic("ERROR", "E_VALUE", "$.rules", "At least one rule is required.")
        )

    for rule_index, rule in enumerate(spec.rules):
        if rule.section not in sections:
            diagnostics.append(
                Diagnostic(
                    "ERROR",
                    "E_UNKNOWN_SECTION",
                    f"$.rules[{rule_index}].section",
                    f"Unknown section '{rule.section}'.",
                )
            )
        for dependency_index, dependency in enumerate(rule.requires):
            if dependency not in rules:
                diagnostics.append(
                    Diagnostic(
                        "ERROR",
                        "E_UNKNOWN_RULE",
                        f"$.rules[{rule_index}].requires[{dependency_index}]",
                        f"Unknown rule '{dependency}'.",
                    )
                )
        for field_name, identifiers in (("introduces", rule.introduces), ("uses", rule.uses)):
            for term_index, term in enumerate(identifiers):
                if term not in terms:
                    diagnostics.append(
                        Diagnostic(
                            "ERROR",
                            "E_UNKNOWN_TERM",
                            f"$.rules[{rule_index}].{field_name}[{term_index}]",
                            f"Unknown term '{term}'.",
                        )
                    )

    for step_index, step in enumerate(spec.walkthrough):
        for reference_index, reference in enumerate(step.rules):
            path = f"$.walkthrough[{step_index}].rules[{reference_index}]"
            walkthrough_rule = rules.get(reference)
            if walkthrough_rule is None:
                diagnostics.append(
                    Diagnostic("ERROR", "E_UNKNOWN_RULE", path, f"Unknown rule '{reference}'.")
                )
            elif walkthrough_rule.tier != "core":
                diagnostics.append(
                    Diagnostic(
                        "ERROR",
                        "E_WALKTHROUGH_NON_CORE",
                        path,
                        f"Walkthrough rule '{reference}' must be core.",
                    )
                )

    introducers: dict[str, list[Rule]] = {identifier: [] for identifier in terms}
    users: dict[str, list[Rule]] = {identifier: [] for identifier in terms}
    for rule in spec.rules:
        for term in rule.introduces:
            if term in introducers:
                introducers[term].append(rule)
        for term in rule.uses:
            if term in users:
                users[term].append(rule)

    for term_index, term_model in enumerate(spec.terms):
        term_introducers = introducers[term_model.id]
        term_users = users[term_model.id]
        if not term_users:
            diagnostics.append(
                Diagnostic(
                    "WARNING",
                    "W_UNUSED_TERM",
                    f"$.terms[{term_index}].id",
                    f"Term '{term_model.id}' is never used.",
                )
            )
        if term_users and not term_introducers:
            diagnostics.append(
                Diagnostic(
                    "ERROR",
                    "E_TERM_UNINTRODUCED",
                    f"$.terms[{term_index}].id",
                    f"Used term '{term_model.id}' has no introducing rule.",
                )
            )
        if len(term_introducers) > 1:
            rule_list = ", ".join(rule.id for rule in term_introducers)
            diagnostics.append(
                Diagnostic(
                    "ERROR",
                    "E_TERM_MULTI_INTRO",
                    f"$.terms[{term_index}].id",
                    f"Term '{term_model.id}' is introduced by multiple rules: {rule_list}.",
                )
            )

    edges: dict[str, set[str]] = {rule.id: set() for rule in spec.rules}
    edge_paths: dict[tuple[str, str], str] = {}
    for rule_index, rule in enumerate(spec.rules):
        for dependency_index, dependency in enumerate(rule.requires):
            if dependency in rules:
                edges[dependency].add(rule.id)
                edge_paths.setdefault(
                    (dependency, rule.id),
                    f"$.rules[{rule_index}].requires[{dependency_index}]",
                )
        for term_index, term in enumerate(rule.uses):
            term_introducers = introducers.get(term, [])
            if len(term_introducers) == 1 and term_introducers[0].id != rule.id:
                dependency = term_introducers[0].id
                edges[dependency].add(rule.id)
                edge_paths.setdefault(
                    (dependency, rule.id),
                    f"$.rules[{rule_index}].uses[{term_index}]",
                )

    for (dependency, target), path in edge_paths.items():
        if _TIER_RANK[rules[dependency].tier] > _TIER_RANK[rules[target].tier]:
            diagnostics.append(
                Diagnostic(
                    "ERROR",
                    "E_TIER_DEPENDENCY",
                    path,
                    f"{rules[target].tier} rule '{target}' cannot depend on "
                    f"{rules[dependency].tier} rule '{dependency}'.",
                )
            )

    all_rule_ids = set(rules)
    _, cyclic = _topological_ids(all_rule_ids, edges, lambda identifier: (0, 0, identifier))
    if cyclic:
        diagnostics.append(
            Diagnostic(
                "ERROR",
                "E_DEPENDENCY_CYCLE",
                "$.rules",
                f"Dependency cycle involves: {', '.join(cyclic)}.",
            )
        )

    max_tier = _PROFILE_RANK[profile]
    selected = {rule.id for rule in spec.rules if _TIER_RANK[rule.tier] <= max_tier}
    for rule in spec.rules:
        if rule.id in selected and rule.reminder is None:
            diagnostics.append(
                Diagnostic(
                    "WARNING",
                    "W_NO_REMINDER",
                    f"$.rules[{rule_indexes[rule.id]}].reminder",
                    f"Selected rule '{rule.id}' has no player-aid reminder.",
                )
            )

    if any(diagnostic.severity == "ERROR" for diagnostic in diagnostics):
        return CompilationResult(None, tuple(diagnostics))

    def teaching_key(identifier: str) -> tuple[int, int, str]:
        rule = rules[identifier]
        return (sections[rule.section].order, rule.order, rule.id)

    ordered_ids, _ = _topological_ids(selected, edges, teaching_key)
    assert ordered_ids is not None
    guide = CompiledGuide(spec, profile, tuple(rules[identifier] for identifier in ordered_ids))
    return CompilationResult(guide, tuple(diagnostics))
