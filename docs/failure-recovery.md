# Failure recovery

TeachGraph fails fast and prints a stable code plus a JSON-style location. Repair the
first structural family, rerun `check`, then build only after validation is green.

## User-facing diagnostics

| Code family | Cause | Repair |
| --- | --- | --- |
| `E_INPUT_*` | File missing, unreadable, or over 2 MiB | Confirm the path and permissions; split unexpectedly large source material |
| `E_JSON_SYNTAX` | Invalid or non-UTF-8 JSON | Open the reported line in a JSON-aware editor and save as UTF-8 |
| `E_DUPLICATE_KEY` | One JSON object repeats a key | Keep the intended value and remove the duplicate key |
| `E_TYPE`, `E_REQUIRED`, `E_UNKNOWN_FIELD`, `E_VALUE`, `E_ID` | Schema contract violation | Compare the location with `examples/lantern-ferry.json` and `docs/spec.md` |
| `E_DUPLICATE_ID` | Two sections, terms, or rules share an ID | Rename one ID and update its references |
| `E_UNKNOWN_*` | A section, rule, or term reference has no declaration | Correct the typo or add the missing declaration |
| `E_TERM_UNINTRODUCED` | A used term has no teaching rule | Add the term ID to exactly one rule's `introduces` array |
| `E_TERM_MULTI_INTRO` | More than one rule introduces a term | Choose one canonical introduction; later rules should only `uses` it |
| `E_TIER_DEPENDENCY` | Core depends on optional/advanced, or optional depends on advanced | Move the prerequisite down a tier or move the dependent rule up |
| `E_DEPENDENCY_CYCLE` | Explicit and/or vocabulary edges form a loop | Remove the false prerequisite or move the shared concept to an earlier rule |
| `E_WALKTHROUGH_NON_CORE` | First-round walkthrough cites non-core material | Cite a core rule or move that step out of the first-round walkthrough |
| `W_UNUSED_TERM` | Declared term is never used | Remove it or reference it from the relevant rule; use `--strict` in CI |
| `W_NO_REMINDER` | Selected rule has no player-aid line | Add a concise `reminder` or accept the warning without `--strict` |
| `E_OUTPUT_NOT_EMPTY` | Build target already contains files | Choose a new directory or intentionally clear only the previous generated directory |
| `E_OUTPUT_IO` | Output could not be created or written | Check parent permissions and available disk space |

Cycle errors list all nodes left in the cyclic region. Start with explicit `requires`
between those rules, then inspect terms introduced by one listed rule and used by another.

## Development gate failures

Set a repository-local uv cache first on Windows environments where the profile cache is
unavailable:

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
```

Then use the narrow repair command:

| Gate output | Repair flow |
| --- | --- |
| `uv lock --check` | Run `uv lock`, review `uv.lock`, then rerun the gate |
| Ruff format failure | Run `uv run ruff format src tests scripts` |
| Ruff lint failure | Run `uv run ruff check src tests scripts`, fix the reported rule |
| mypy failure | Fix the first contract mismatch; do not silence it with broad `Any` |
| pytest failure | Run the reported test file directly with `uv run pytest path/to/test.py -q` |
| coverage below 90% | Add a behavior-focused test for an uncovered real boundary or branch |
| package or wheel smoke failure | Run `uv build`, then inspect the first failing package/install command printed by the gate |
| `uv audit --locked` | Identify advisory reachability and update the pinned dependency without forced remediation |

Full retry:

```console
uv sync --locked
uv audit --locked
uv run python scripts/check.py
```

The check script prints every subprocess before running it. The first non-zero command is
the repair starting point; later checks have not been claimed as passed.
