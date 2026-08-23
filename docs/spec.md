# TeachGraph v0.1 specification

Status: implementation contract  
Version: 1.0  
Date: 2026-08-23

## 1. Product contract

TeachGraph reads one UTF-8 JSON file, validates it at the CLI boundary, derives a rule
dependency graph, and emits teaching documents only when the graph is valid. Runtime
operation is offline and uses no third-party service.

Public commands:

```console
teachgraph check SPEC [--strict]
teachgraph build SPEC --out DIRECTORY [--profile PROFILE] [--strict]
teachgraph --version
```

`PROFILE` is one of:

- `first-game`: core rules only.
- `standard`: core and optional rules; this is the default.
- `complete`: core, optional, and advanced rules.

Exit status `0` means success, `1` means the spec or requested build is invalid, and
argparse retains exit status `2` for malformed command usage.

Diagnostics are deterministic lines with this contract:

```text
ERROR E_CODE json.path: Human-readable explanation
WARNING W_CODE json.path: Human-readable explanation
```

`--strict` promotes the presence of warnings to exit status `1`; it does not relabel
warnings as errors.

## 2. JSON schema contract

The root object has exactly these required fields:

```json
{
  "schema_version": 1,
  "game": {
    "title": "Lantern Ferry",
    "tagline": "Carry cargo before the tide turns.",
    "players": {"min": 2, "max": 4},
    "play_time_minutes": 25
  },
  "sections": [
    {"id": "goal", "title": "Goal", "order": 10}
  ],
  "terms": [
    {"id": "harbor", "label": "Harbor", "definition": "A destination on the map."}
  ],
  "rules": [
    {
      "id": "reach_harbors",
      "title": "Reach harbors",
      "explanation": "Move cargo between harbors.",
      "section": "goal",
      "tier": "core",
      "order": 10,
      "requires": [],
      "introduces": ["harbor"],
      "uses": ["harbor"],
      "reminder": "Deliver cargo to score."
    }
  ],
  "walkthrough": [
    {
      "title": "Choose a route",
      "instruction": "Point to one connected harbor.",
      "rules": ["reach_harbors"]
    }
  ]
}
```

IDs match `[a-z][a-z0-9_]*`. Text fields are non-empty strings. `order` is an integer.
Player counts and play time are positive integers, and minimum players cannot exceed
maximum players. Unknown root or object fields fail so authoring mistakes do not become
silent output changes.

Every section, term, and rule ID is unique in its namespace. A rule points to one known
section, has a tier of `core`, `optional`, or `advanced`, and references only known rules
and terms. Every used term has exactly one introducing rule; using and introducing a term
in the same rule is valid.

Walkthroughs represent the first teaching round and may reference core rules only.

## 3. Graph semantics

The graph contains one node per rule and two edge types:

1. Explicit edge `A -> B` when rule B lists A in `requires`.
2. Term edge `A -> B` when A introduces a term used by B and A is not B.

The compiler rejects cycles. It also rejects a dependency from a lower tier to a higher
tier: core cannot depend on optional or advanced, and optional cannot depend on advanced.
This guarantees every profile is dependency-closed.

A stable Kahn topological sort chooses among ready rules by section order, rule order,
then rule ID. Output order is therefore reproducible across platforms and input object
layout.

## 4. Output contract

`build` validates and renders all content in memory before creating files. The output
directory must be absent or empty. A successful build writes exactly:

- `teacher-guide.md`: metadata, ordered explanations grouped by section, and walkthrough.
- `player-aid.md`: selected non-empty reminders grouped by section.
- `guide.html`: self-contained semantic HTML with escaped author text and no JavaScript.
- `manifest.json`: compiler version, profile, ordered rule IDs, and artifact names.

The compiler never interprets author text as HTML. The HTML artifact encodes all text.
The input size limit is 2 MiB to bound local resource use.

## 5. Stable diagnostic catalogue

Boundary/parser codes:

- `E_INPUT_IO`, `E_INPUT_TOO_LARGE`, `E_JSON_SYNTAX`, `E_DUPLICATE_KEY`
- `E_TYPE`, `E_REQUIRED`, `E_UNKNOWN_FIELD`, `E_VALUE`, `E_ID`

Graph codes:

- `E_DUPLICATE_ID`, `E_UNKNOWN_SECTION`, `E_UNKNOWN_RULE`, `E_UNKNOWN_TERM`
- `E_TERM_UNINTRODUCED`, `E_TERM_MULTI_INTRO`, `E_TIER_DEPENDENCY`
- `E_DEPENDENCY_CYCLE`, `E_WALKTHROUGH_NON_CORE`

Warnings:

- `W_UNUSED_TERM`: a declared term is never used.
- `W_NO_REMINDER`: a selected turn/scoring/end rule has no player-aid reminder.

Build code:

- `E_OUTPUT_NOT_EMPTY`, `E_OUTPUT_IO`

## 6. Acceptance criteria

1. `teachgraph check examples/lantern-ferry.json` exits `0` with no warnings.
2. Building the example under all three profiles produces the four documented artifacts,
   with dependency-correct deterministic rule ordering.
3. Cycle, unknown-term, and core-to-optional fixtures exit `1` with their stable codes.
4. HTML rendering escapes markup-shaped author text; no author-controlled HTML executes.
5. A built wheel installs into a clean environment; its `teachgraph` executable passes
   the example and produces the same manifest order.
6. Ruff formatting/lint, strict mypy, pytest with at least 90% branch coverage, package
   build, and wheel smoke tests pass from `scripts/check.py`.
7. CI runs the same release gate on Windows/Python 3.14 and Linux/Python 3.11.

## 7. Abuse cases

- Oversized JSON is rejected before parsing.
- Duplicate JSON keys are rejected instead of silently overwriting earlier data.
- Paths from the spec are never executed or used as output filenames.
- Markup-shaped text is escaped in HTML output.
- A non-empty output directory is not overwritten.

