"""Render a valid compiled guide into deterministic offline artifacts."""

from __future__ import annotations

import html
import json

from teachgraph import __version__
from teachgraph.compiler import CompiledGuide

ARTIFACT_NAMES = (
    "teacher-guide.md",
    "player-aid.md",
    "guide.html",
    "manifest.json",
)


def _markdown_text(value: str) -> str:
    return html.escape(value, quote=False)


def _teacher_markdown(guide: CompiledGuide) -> str:
    game = guide.spec.game
    sections = {section.id: section for section in guide.spec.sections}
    terms = {term.id: term for term in guide.spec.terms}
    lines = [
        f"# {_markdown_text(game.title)} — Teacher Guide",
        "",
        f"> {_markdown_text(game.tagline)}",
        "",
        f"- **Players:** {game.players.minimum}-{game.players.maximum}",
        f"- **Play time:** {game.play_time_minutes} minutes",
        f"- **Profile:** `{guide.profile}`",
        "",
        "## Teaching script",
        "",
    ]
    current_section: str | None = None
    for number, rule in enumerate(guide.ordered_rules, start=1):
        if rule.section != current_section:
            lines.extend((f"### {_markdown_text(sections[rule.section].title)}", ""))
            current_section = rule.section
        tier = "" if rule.tier == "core" else f" _({rule.tier.title()})_"
        lines.extend(
            (
                f"#### {number}. {_markdown_text(rule.title)}{tier}",
                "",
                _markdown_text(rule.explanation),
                "",
            )
        )
        for term_id in rule.introduces:
            term = terms[term_id]
            lines.extend(
                (
                    f"**Introduce:** **{_markdown_text(term.label)}** — "
                    f"{_markdown_text(term.definition)}",
                    "",
                )
            )
        if rule.reminder is not None:
            lines.extend((f"**Table reminder:** {_markdown_text(rule.reminder)}", ""))

    lines.extend(("## First-round walkthrough", ""))
    if guide.spec.walkthrough:
        for number, step in enumerate(guide.spec.walkthrough, start=1):
            references = ", ".join(f"`{rule_id}`" for rule_id in step.rules)
            lines.extend(
                (
                    f"### {number}. {_markdown_text(step.title)}",
                    "",
                    _markdown_text(step.instruction),
                    "",
                    f"_Rules reinforced: {references}_",
                    "",
                )
            )
    else:
        lines.extend(("No walkthrough steps supplied.", ""))
    return "\n".join(lines).rstrip() + "\n"


def _player_aid_markdown(guide: CompiledGuide) -> str:
    game = guide.spec.game
    sections = {section.id: section for section in guide.spec.sections}
    lines = [
        f"# {_markdown_text(game.title)} — Player Aid",
        "",
        f"Profile: `{guide.profile}` · {game.players.minimum}-{game.players.maximum} players · "
        f"{game.play_time_minutes} minutes",
        "",
    ]
    current_section: str | None = None
    for rule in guide.ordered_rules:
        if rule.reminder is None:
            continue
        if rule.section != current_section:
            lines.extend((f"## {_markdown_text(sections[rule.section].title)}", ""))
            current_section = rule.section
        lines.extend(
            (
                f"- **{_markdown_text(rule.title)}:** {_markdown_text(rule.reminder)}",
                "",
            )
        )

    selected_terms = {
        term_id for rule in guide.ordered_rules for term_id in (*rule.introduces, *rule.uses)
    }
    lines.extend(("## Quick glossary", ""))
    for term in guide.spec.terms:
        if term.id in selected_terms:
            lines.extend(
                (
                    f"- **{_markdown_text(term.label)}:** {_markdown_text(term.definition)}",
                    "",
                )
            )
    return "\n".join(lines).rstrip() + "\n"


def _html_guide(guide: CompiledGuide) -> str:
    game = guide.spec.game
    sections = {section.id: section for section in guide.spec.sections}
    terms = {term.id: term for term in guide.spec.terms}
    lines = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(game.title)} — Teacher Guide</title>",
        "<style>",
        ":root{color-scheme:light;--ink:#17212b;--muted:#52606d;--paper:#fffdf7;"
        "--accent:#b6462c;--line:#dfd8c8}",
        "*{box-sizing:border-box}body{margin:0;background:#f0eadc;color:var(--ink);"
        "font:17px/1.6 ui-serif,Georgia,serif}",
        "main{max-width:860px;margin:0 auto;padding:3rem clamp(1.25rem,4vw,4rem);"
        "background:var(--paper);min-height:100vh}",
        "h1,h2,h3{line-height:1.15}h1{font-size:clamp(2rem,6vw,4rem);margin:.2rem 0}"
        "h2{margin-top:2.5rem;border-bottom:1px solid var(--line);padding-bottom:.35rem}",
        ".tagline,.meta{color:var(--muted)}.teaching-steps{padding-left:1.4rem}"
        ".teaching-steps>li{padding:1rem 0 1.5rem 1rem;border-bottom:1px solid var(--line)}",
        ".tier{font:700 .75rem/1 ui-sans-serif,system-ui;text-transform:uppercase;"
        "letter-spacing:.08em;color:var(--accent)}",
        ".term,.reminder{margin:.8rem 0;padding:.65rem .8rem;background:#f7f1e4;"
        "border-left:3px solid var(--accent)}code{font-size:.85em}",
        "</style>",
        "</head>",
        "<body>",
        "<main>",
        f"<h1>{html.escape(game.title)}</h1>",
        f'<p class="tagline">{html.escape(game.tagline)}</p>',
        f'<p class="meta">{game.players.minimum}-{game.players.maximum} players · '
        f"{game.play_time_minutes} minutes · {html.escape(guide.profile)} profile</p>",
        "<h2>Teaching script</h2>",
        '<ol class="teaching-steps">',
    ]
    current_section: str | None = None
    for rule in guide.ordered_rules:
        section_heading = ""
        if rule.section != current_section:
            section_heading = f"<h3>{html.escape(sections[rule.section].title)}</h3>"
            current_section = rule.section
        tier = "" if rule.tier == "core" else f'<span class="tier">{rule.tier}</span> '
        lines.extend(
            (
                f"<li>{section_heading}{tier}<strong>{html.escape(rule.title)}</strong>",
                f"<p>{html.escape(rule.explanation)}</p>",
            )
        )
        for term_id in rule.introduces:
            term = terms[term_id]
            lines.append(
                f'<p class="term"><strong>{html.escape(term.label)}:</strong> '
                f"{html.escape(term.definition)}</p>"
            )
        if rule.reminder is not None:
            lines.append(f'<p class="reminder">{html.escape(rule.reminder)}</p>')
        lines.append("</li>")
    lines.extend(("</ol>", "<h2>First-round walkthrough</h2>", "<ol>"))
    for step in guide.spec.walkthrough:
        references = ", ".join(step.rules)
        lines.append(
            f"<li><strong>{html.escape(step.title)}</strong><p>{html.escape(step.instruction)}</p>"
            f"<small>Rules reinforced: {html.escape(references)}</small></li>"
        )
    if not guide.spec.walkthrough:
        lines.append("<li>No walkthrough steps supplied.</li>")
    lines.extend(("</ol>", "</main>", "</body>", "</html>"))
    return "\n".join(lines) + "\n"


def _manifest(guide: CompiledGuide) -> str:
    value = {
        "artifacts": list(ARTIFACT_NAMES),
        "compiler": {"name": "teachgraph", "version": __version__},
        "game": {"title": guide.spec.game.title},
        "profile": guide.profile,
        "rule_order": [rule.id for rule in guide.ordered_rules],
        "schema_version": guide.spec.schema_version,
    }
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_artifacts(guide: CompiledGuide) -> dict[str, str]:
    """Render every v0.1 artifact in the documented filename order."""

    return {
        "teacher-guide.md": _teacher_markdown(guide),
        "player-aid.md": _player_aid_markdown(guide),
        "guide.html": _html_guide(guide),
        "manifest.json": _manifest(guide),
    }
