<!-- Title: Conventional Commits, e.g. "feat(api): accept a time zone". The title becomes the commit on main. -->
<!-- The path every change follows: docs/EVOLVING.md -->

## Summary

<!-- What changes and why, in a few lines. -->

## Decision

<!-- ADR added, or "none needed" (docs/adr/). -->

## Verified

<!-- What was run: uv run ruff check --extend-exclude=.agents,.claude . && uv run ruff format --check --extend-exclude=.agents,.claude . && uv run pytest, a real run of the feature. State what was NOT verified. -->

## Checklist (docs/EVOLVING.md)

- [ ] ADR when the shape of the system changes
- [ ] Tests with the code; `uv run ruff check --extend-exclude=.agents,.claude . && uv run ruff format --check --extend-exclude=.agents,.claude . && uv run pytest` passes
- [ ] Affected tutorials, how-to guides, reference and explanation updated (README, `docs/ENGINEERING.md`, roadmap) where the change makes them stale
- [ ] Commits and PR title follow Conventional Commits
