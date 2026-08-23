# Contributing

TeachGraph welcomes focused fixes, new diagnostics, renderer improvements, and original
examples.

## Ground rules

- Keep runtime dependencies at zero unless a concrete requirement cannot be met with the
  standard library.
- Treat `schema_version`, diagnostic codes, exit statuses, and artifact filenames as
  public contracts.
- Validate external JSON and filesystem input at the CLI/parser boundary; internal typed
  models are trusted.
- Never add commercial rulebook text, art, trademarks presented as affiliation, or other
  material without redistribution permission.
- A behavior change starts with a failing test and updates `docs/spec.md` when it changes
  the public contract.

## Setup

```console
uv sync --locked
uv run pytest
```

Before opening a pull request:

```console
uv audit --locked
uv run python scripts/check.py
```

The full gate must pass on the changed platform. CI repeats it on Windows and Linux.

## Commit scope

Keep commits reviewable and avoid unrelated cleanup. A useful sequence is test, minimal
implementation, then documentation. Include a deliberately invalid fixture when adding a
new diagnostic family.
