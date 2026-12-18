# Lang PoC

Runnable demos of LangChain and LangGraph on a local Ollama model.

## Status

Proof of concept. All seven demos run end to end on `qwen3:14b` through Ollama; the tests run offline
with scripted fake models, so CI needs no model.

## Getting started

Needs [uv](https://docs.astral.sh/uv/) and a running [Ollama](https://ollama.com) with the two default models:

```bash
ollama pull qwen3:14b && ollama pull embeddinggemma
uv sync
uv run lang-poc ui            # open the playground in your browser: start here
```

The playground (`http://127.0.0.1:8765`) explains each demo in plain words, draws its flowchart and lights up
each step as it runs, shows every model call and tool call as it happens, and lets you change the inputs (or apply
one of the "ideas to try") to see what changes. Each page also gives the terminal command, the test and the file
to edit.

![The tools demo in the playground: the model called stock_level twice and the calculator once](docs/images/playground-tools.png)

Without a browser:

```bash
uv run lang-poc --help        # list the demos
uv run lang-poc tools         # run one in the terminal
uv run pytest                 # offline tests, no model needed
```

Real output of `uv run lang-poc tools`:

```
Q: How many apples and pears do we have together, and what is that total raised to the power 1.7?
[model] calls stock_level({'product': 'apples'})
[model] calls stock_level({'product': 'pears'})
[tools] stock_level -> 7
[tools] stock_level -> 42
[model] calls calculator({'expression': '(42 + 7) ** 1.7'})
[tools] calculator -> 747.0219035975933
[model] We have 42 apples and 7 pears, totaling 49 units. When this total is raised to the power of 1.7, the result is approximately 747.02.
```

## The demos

Read them in this order; each file is short and self-contained under `src/lang_poc/demos/`.

| Command | File | What it shows |
| --- | --- | --- |
| `chains` | `chains.py` | **LangChain** LCEL: `prompt \| model \| parser`, `invoke`, `stream`, `batch`, `with_structured_output` (Pydantic) |
| `tools` | `tools_agent.py` | `@tool` functions and `create_agent`, a tool-calling loop; streams each step |
| `rag` | `rag.py` | Embeddings, `InMemoryVectorStore`, a retriever feeding the prompt; refuses when the context lacks the answer |
| `graph` | `graph_basics.py` | **LangGraph** from scratch: typed state, nodes, a conditional edge, a bounded write/review loop, Mermaid diagram |
| `memory` | `memory_agent.py` | Checkpointer memory: one conversation per `thread_id`, state inspection |
| `hitl` | `human_in_loop.py` | Human in the loop: `interrupt()` pauses, `Command(resume=...)` approves, edits or rejects (interactive) |
| `supervisor` | `supervisor.py` | Multi-agent: a supervisor routes with `Command(goto=...)` to a math sub-agent and a writer |

LangChain vs LangGraph in one line: LangChain gives the building blocks (models, prompts, tools, retrievers) and
composes them in straight lines; LangGraph runs them as a stateful graph with loops, branches, persistence and pauses.
`create_agent` is LangChain's ready-made agent, itself a LangGraph graph.

## Choosing the model

Every demo gets its model from `src/lang_poc/llm.py`, configured by environment variables (see `.env.example`):

| Variable | Default | |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | any `init_chat_model` provider: `openai`, `anthropic`, ... |
| `LLM_MODEL` | `qwen3:14b` | `qwen3:8b` is faster but skips tools more often |
| `LLM_BASE_URL` | provider default | e.g. a LiteLLM proxy |
| `LLM_REASONING` | `false` | Ollama only: let thinking models think (much slower) |
| `LLM_TEMPERATURE` | `0` | |
| `LANG_POC_PORT` | `8765` | playground port; `LANG_POC_NO_BROWSER=1` skips opening a tab |
| `EMBED_PROVIDER` / `EMBED_MODEL` / `EMBED_BASE_URL` | `ollama` / `embeddinggemma` / `LLM_BASE_URL` | for `rag` |

Through a LiteLLM proxy (OpenAI-compatible), no code change:

```bash
LLM_PROVIDER=openai LLM_BASE_URL=http://localhost:4000 OPENAI_API_KEY=sk-litellm LLM_MODEL=<alias> uv run lang-poc chains
```

## Documentation

- [Documentation by task](docs/README.md)
- [Contributing](CONTRIBUTING.md): the workflow from idea to release, commits, checks.
- [Engineering](docs/ENGINEERING.md): how it is built.
- [How it evolves](docs/EVOLVING.md): the path every change follows.
- [Decision records](docs/adr/README.md): why it is shaped this way.
- [Roadmap](ROADMAP.md)
- [Security](SECURITY.md) · [Support](SUPPORT.md) · [Code of conduct](CODE_OF_CONDUCT.md)

## Working with coding agents

`AGENTS.md` is the single source of the rules for Claude Code, Codex, Gemini CLI, GitHub Copilot and other agents;
`CLAUDE.md`, `GEMINI.md` and `.github/copilot-instructions.md` point to it.

## Licence

MIT, see [LICENSE](LICENSE).
