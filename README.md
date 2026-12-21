# TeachGraph

[![CI](https://github.com/KanadeK/teachgraph/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/teachgraph/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/teachgraph)](https://github.com/KanadeK/teachgraph/releases)
[![Python](https://img.shields.io/badge/Python-3.11--3.14-3776AB)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

[简体中文](docs/README.zh-CN.md)

TeachGraph compiles dependency-aware board-game rules into a teacher script, a
first-round walkthrough, and a compact player aid. It catches the structural mistakes
that make a table teach confusing: cycles, undefined terms, rules introduced before
their prerequisites, and core rules that secretly require optional material.

It is an offline command-line tool with no runtime dependencies, account, API key, game
corpus, or hosted service.

## Why this is different

TeachGraph is not a rules chatbot, a game simulator, or a helper for one published game.
Authors supply one explicit JSON source of truth. The compiler derives both declared
rule dependencies and implicit vocabulary dependencies, proves the requested profile is
closed, then produces four deterministic artifacts.

```text
rules.json
   │
   ├─ boundary validation ── duplicate keys, types, IDs, references
   │
   ├─ dependency compiler ── rule edges + term-introduction edges + tier checks
   │
   └─ render
       ├─ teacher-guide.md
       ├─ player-aid.md
       ├─ guide.html
       └─ manifest.json
```

The [idea brief](docs/ideas/teachgraph.md) records the dated novelty screen and the
boundary against adjacent projects.

## Install

Download the wheel from the latest [GitHub Release](https://github.com/KanadeK/teachgraph/releases),
then install it as a standalone tool:

```console
uv tool install ./teachgraph-0.1.0-py3-none-any.whl
teachgraph --version
```

Or run directly from a checkout:

```console
uv sync --locked
uv run teachgraph --version
```

## Quick start

Validate the original fictional example:

```console
teachgraph check examples/lantern-ferry.json
```

Expected result:

```text
OK examples/lantern-ferry.json: 12 rules, 7 terms
```

Build a guide for a first play:

```console
teachgraph build examples/lantern-ferry.json --out build/lantern-first --profile first-game
```

Build profiles are dependency-closed:

| Profile | Included tiers | Intended use |
| --- | --- | --- |
| `first-game` | core | Teach the shortest complete first play |
| `standard` | core + optional | Normal table teach; default |
| `complete` | core + optional + advanced | Full rules reference |

The output directory must be absent or empty. TeachGraph will not overwrite unrelated
files.

## Authoring model

A spec declares game metadata, ordered sections, vocabulary terms, rules, and a core-only
first-round walkthrough. Each rule can:

- explicitly require earlier rules;
- introduce terms;
- use terms, creating implicit edges from the introducing rule;
- belong to `core`, `optional`, or `advanced` material;
- provide a short reminder for the generated player aid.

Start from [`examples/lantern-ferry.json`](examples/lantern-ferry.json). The complete,
versioned contract and diagnostic catalogue are in [`docs/spec.md`](docs/spec.md).

## Real failure paths

These fixtures are intentionally invalid and must exit with status `1`:

```console
teachgraph check examples/invalid-cycle.json
# ERROR E_DEPENDENCY_CYCLE ...

teachgraph check examples/invalid-unknown-term.json
# ERROR E_UNKNOWN_TERM ...

teachgraph check examples/invalid-tier-dependency.json
# ERROR E_TIER_DEPENDENCY ...
```

Diagnostics use stable codes and JSON-style locations:

```text
ERROR E_UNKNOWN_RULE $.rules[3].requires[0]: Unknown rule 'missing'.
```

Use `--strict` when warnings, such as a selected rule without a reminder, must fail CI.
The [failure recovery guide](docs/failure-recovery.md) maps each diagnostic family to a
repair command or edit.

## Development and acceptance

Windows PowerShell:

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
uv sync --locked
uv audit --locked
uv run python scripts/check.py
```

Linux/macOS:

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --locked
uv audit --locked
uv run python scripts/check.py
```

The release gate runs formatting, lint, strict type checking, 90% branch coverage,
all three build profiles, invalid-fixture exits, deterministic artifact comparison,
source/wheel packaging, and a clean-environment installed-CLI smoke test. The same gate
runs on Windows/Python 3.14 and Linux/Python 3.11 in GitHub Actions.

## Project boundaries

v0.1 deliberately excludes AI extraction, rules Q&A, copyrighted commercial rules,
game-state execution, probability solving, a web editor, accounts, and PDF rendering.
Those are different products, not hidden placeholders.

See [CONTRIBUTING.md](CONTRIBUTING.md) for changes and [SECURITY.md](SECURITY.md) for the
local threat model and private vulnerability reporting route.

## License

[MITNC-1.0](LICENSE)

