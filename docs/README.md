# Lang PoC documentation

Runnable demos of LangChain and LangGraph on a local Ollama model.

## Tutorials

[Get started](../README.md#getting-started). Follow the setup steps and run the project checks.
<!-- Add a first product exercise with sample input, a visible result and a way to start over. -->

## How-to guides

[Take a change from idea to release](EVOLVING.md).
[Set up the development environment](../CONTRIBUTING.md#setup).

## Reference

[Check the contribution rules](../CONTRIBUTING.md).
[Commit format](../CONTRIBUTING.md#commits).
The configured [quality gate](ENGINEERING.md#quality-gate) is `uv run ruff check --extend-exclude=.agents,.claude . && uv run ruff format --check --extend-exclude=.agents,.claude . && uv run pytest`.

## Explanation

[Explore the architecture](ENGINEERING.md) and [the decisions behind it](adr/README.md).
[Why agents share one instruction file](adr/0003-one-agent-instruction-file.md).

<!-- Diátaxis. Keep one main purpose per page and link related material. -->
