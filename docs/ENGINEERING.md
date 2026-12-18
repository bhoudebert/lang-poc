# Engineering

How Lang PoC is built. Keep this page true: update it in the same pull request as an architectural change.

## Overview

Runnable demos of LangChain and LangGraph on a local Ollama model.

A CLI (`lang-poc <demo>`, `src/lang_poc/cli.py`) imports one demo module and calls its `run()`. The demo builds a
LangChain chain or LangGraph graph around the model returned by `src/lang_poc/llm.py`, which reads the provider and
model from the environment.

```
lang-poc <demo> -> demos/<module>.run() -> build_*(model) -> chain / graph -> llm.chat_model() -> Ollama | LiteLLM | ...
lang-poc ui     -> web.py -> POST /api/run/<demo> -> RUNNERS[demo] -> same build_*(model) -> NDJSON events -> page
```

The playground reuses the demo builders; `web.py` only turns each LangGraph `stream_mode="updates"` chunk (or
each chain stage) into an event the page draws on its flowchart.

## Layout

```
src/lang_poc/llm.py     model and embeddings factory (env-configured)
src/lang_poc/cli.py     the demo registry and entry point
src/lang_poc/web.py     the playground server: runs a demo, streams its steps as JSON lines
src/lang_poc/static/    the playground page (one HTML file, no build)
src/lang_poc/demos/     one module per demo
tests/                  offline tests with a scripted fake model
docs/       this page, the workflow (EVOLVING.md) and the decision records (adr/)
```

## Key decisions

The reasons live in [`docs/adr/`](adr/README.md). The ones that shape everything else:

- [0001](adr/0001-record-architecture-decisions.md) Record architecture decisions
- [0002](adr/0002-conventional-commits-and-automated-releases.md) Conventional Commits and automated releases
- [0003](adr/0003-one-agent-instruction-file.md) One agent instruction file for every agent

## Rules the code enforces

- Tests never need a model: they inject `FakeModel` into the builders. Enforced by CI, which has no Ollama.
- Model output is never executed: `calculator` evaluates a whitelisted AST. Enforced by `test_calculator_refuses_code`.
- Every graph loop is bounded: `MAX_REVISIONS` (graph), `MAX_HANDOFFS` (supervisor), the agent's recursion limit.
  Enforced by `test_graph_stops_at_revision_budget`.

## Quality gate

Run `uv run ruff check --extend-exclude=.agents,.claude . && uv run ruff format --check --extend-exclude=.agents,.claude . && uv run pytest` from the repository root to check your changes.
Check branch protection on `main` before relying on required checks.

## External services

- The model endpoint (Ollama by default). No retry, rate limit or cache: a failure raises and the demo stops,
  which is what a demo should do. Local models are slow; expect seconds to a minute per demo on `qwen3:14b`.
