# ADR 0001: Use a dependency-aware static compiler

Date: 2026-08-23  
Status: accepted

## Context

Board-game teaching tools commonly answer questions, implement one game's helper, or
execute formal game rules. TeachGraph instead needs to prove that human-facing teaching
material introduces prerequisites and vocabulary in a valid order.

## Decision

Use a small offline compiler with four layers:

1. `parser`: validates untrusted JSON once and returns typed immutable models.
2. `compiler`: derives dependency edges, emits diagnostics, and computes stable order.
3. `render`: converts a valid compiled guide into Markdown, HTML, and manifest strings.
4. `cli`: owns files, exit statuses, and terminal output.

The JSON schema is versioned with `schema_version: 1`. Public diagnostic codes and output
filenames are contracts. Runtime code uses only the Python standard library.

## Consequences

- Authors get deterministic, reviewable output and actionable structural errors.
- The core is testable without a filesystem or browser.
- The project deliberately does not infer rules from prose; authoring remains explicit.
- Future schema changes must be additive or use a new schema version.

