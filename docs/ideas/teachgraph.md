# Idea brief: TeachGraph

Date: 2026-08-23

## The unmet job

The person teaching a modern board game must turn a rulebook into a sequence: explain
the goal, introduce components, demonstrate a turn, cover scoring, and avoid naming a
concept before the table knows what it means. Community discussions repeatedly describe
the work as a custom script or cheat-sheet exercise rather than a solved authoring
workflow:

- [How to explain board games to new players](https://www.reddit.com/r/boardgames/comments/cqgt0v/)
- [How do you teach games?](https://www.reddit.com/r/boardgames/comments/1dvyvc6/)
- [PlayerAid community library](https://playeraid.net/)

The v0.1 job is therefore narrow: compile an author-written, structured rule graph into
teaching artifacts, while proving that every prerequisite and term appears in time.

## Novelty screen

Searches covered GitHub, general web results, and the local project inventory. The
closest public projects found were adjacent, not equivalent:

| Adjacent project | What it does | TeachGraph boundary |
| --- | --- | --- |
| [Indoneasier](https://github.com/adamnfish/indoneasier) | Interactive aid for one published game | TeachGraph is game-agnostic and compiles source data |
| [tabletop-engine](https://github.com/JanPokorny/tabletop-engine) | Models and executes tabletop game rules | TeachGraph orders explanations; it does not execute gameplay |
| [4Hammer](https://github.com/rl-language/4Hammer) | Compiles executable game logic | TeachGraph compiles human teaching documents |
| [PlayerAid](https://playeraid.net/) | Hosts community-authored finished aids | TeachGraph validates and generates aids from one source |

No exact `TeachGraph` GitHub repository or PyPI package surfaced in exact-name searches.
Search cannot prove universal absence, so the defensible novelty claim is functional:
dependency-aware teaching compilation plus static diagnostics and multi-artifact output.

The local exclusion pass also rejected previously built or discussed families: route and
packing solvers, multi-dish scheduling, repository/release preflights, data-query tools,
and migration-fidelity auditors. TeachGraph neither wraps nor renames those workflows.

## Users and outcome

- Board-game designers testing whether a draft can be taught coherently.
- Reviewers and demo teams who repeatedly teach prototypes.
- Enthusiasts who maintain player aids and want one validated source of truth.

Success means an author can find a structural teaching defect before game night and can
produce a usable guide without a hosted service, API key, or manual copy/paste between
documents.

## v0.1 scope

- JSON input with sections, terms, rules, tiers, dependencies, and walkthrough steps.
- Stable diagnostics for invalid references, term-order defects, tier violations, and
  cycles.
- Deterministic teaching order derived from explicit and term-introduction dependencies.
- `first-game`, `standard`, and `complete` compilation profiles.
- Markdown teacher guide, Markdown player aid, self-contained HTML guide, and JSON
  manifest.
- Original fictional example plus deliberately invalid examples.

## Explicit non-goals

- No AI rulebook extraction or rules Q&A.
- No copyrighted commercial rulebook corpus.
- No game-state engine, probability solver, or opponent AI.
- No web editor, account system, collaboration backend, or PDF renderer.
- No custom profile language in v0.1.

