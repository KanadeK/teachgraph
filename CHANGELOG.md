# Changelog

All notable changes are documented here.

## [0.1.0] - 2026-08-23

### Added

- Versioned JSON contract for game metadata, sections, vocabulary, rule tiers,
  dependencies, reminders, and first-round walkthroughs.
- Static diagnostics for boundary errors, invalid references, term introduction defects,
  dependency cycles, tier inversions, and walkthrough misuse.
- Stable dependency ordering from explicit rules and implicit term-introduction edges.
- `first-game`, `standard`, and `complete` compilation profiles.
- Deterministic Markdown teacher guide, Markdown player aid, self-contained escaped HTML,
  and JSON manifest.
- Original Lantern Ferry example plus cycle, unknown-term, and tier-inversion failures.
- Windows/Linux CI, locked build tooling, package audit, wheel/source packaging, and a
  clean-environment installed-CLI release gate.

[0.1.0]: https://github.com/KanadeK/teachgraph/releases/tag/v0.1.0
