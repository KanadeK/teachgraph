# Implementation plan

## Phase 1: Contract and repository

- Record the novelty screen, scope, schema, diagnostics, and architecture decision.
- Initialize packaging metadata and an independent Git repository.

## Phase 2: Boundary and graph core

- Write failing parser contract tests, then implement typed JSON parsing.
- Write failing graph diagnostics/order tests, then implement compilation.
- Commit after each green slice.

## Phase 3: Artifacts and CLI

- Write failing renderer tests, including HTML escaping.
- Write failing CLI tests for check/build success and documented failures.
- Add the original example and invalid fixtures.

## Phase 4: Release closure

- Add the full local gate, user documentation, recovery guide, CI, changelog, and release
  notes.
- Run local release acceptance and a fresh-context code review; fix every material issue.
- Create the public repository, push, verify CI, create annotated tag `v0.1.0`, verify the
  GitHub Release and assets, then email the owner.

