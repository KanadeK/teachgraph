# TeachGraph

Compile dependency-aware board-game rules into a teachable script, a first-round
walkthrough, and a compact player aid.

TeachGraph is a local-first command-line tool. It does not answer rules questions or
simulate a game. Instead, it catches contradictions in the material used to teach a
game, then emits deterministic documents that introduce every concept before it is
used.

The initial `v0.1.0` implementation is being built against the contract in
[`docs/spec.md`](docs/spec.md).

## Planned public commands

```console
teachgraph check rules.json
teachgraph build rules.json --out build/guide --profile first-game
```

## Development acceptance

```console
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
uv sync --locked
uv run python scripts/check.py
```

See [`docs/failure-recovery.md`](docs/failure-recovery.md) for diagnosis and repair
commands once implementation lands.

## License

[MIT](LICENSE)

