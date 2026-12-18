"""`lang-poc ui`: a local playground that runs the demos and streams every step to the browser.

Standard library HTTP server, one HTML page, no build step. Each run is a POST that answers with
newline-delimited JSON events:

    {"type": "step", "node": "tools", ...}   a node of the chain or graph ran
    {"type": "token", "node": "model", "text": "..."}   a piece of streamed answer
    {"type": "interrupt", "thread_id": "...", "value": {...}}   the graph waits for a human
    {"type": "memory", "threads": {"alice": 4}}   checkpointer contents (memory demo)
    {"type": "error", "message": "..."} / {"type": "done"}
"""

import json
import os
import uuid
import webbrowser
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files

from langchain_core.messages import BaseMessage
from langchain_core.output_parsers import StrOutputParser
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from lang_poc import llm
from lang_poc.demos import chains, graph_basics, human_in_loop, rag, supervisor, tools_agent

# Process-wide state, so the memory and human-in-the-loop demos survive between requests.
MEMORY_SAVER = InMemorySaver()
MEMORY_THREADS: set[str] = set()
HITL_SAVER = InMemorySaver()


def message(m: BaseMessage) -> dict:
    out = {"role": m.type, "text": m.text}
    if getattr(m, "tool_calls", None):
        out["tool_calls"] = [{"name": c["name"], "args": c["args"]} for c in m.tool_calls]
    if m.type == "tool":
        out["name"] = m.name
    return out


def step(node: str, **data) -> dict:
    return {"type": "step", "node": node, **data}


def graph_events(stream, thread_id: str | None = None) -> Iterator[dict]:
    """Turn LangGraph `stream_mode="updates"` chunks into UI events."""
    for chunk in stream:
        for node, update in chunk.items():
            if node == "__interrupt__":
                yield {"type": "interrupt", "thread_id": thread_id, "value": update[0].value}
                continue
            data = {
                key: [message(m) for m in value] if key == "messages" else value
                for key, value in (update or {}).items()
            }
            yield step(node, update=data)


def prompt_step(prompt_value) -> dict:
    return step("prompt", messages=[message(m) for m in prompt_value.to_messages()])


def run_chains(model, p: dict) -> Iterator[dict]:
    if p.get("mode") == "movie":
        prompt_value = chains.MOVIE_PROMPT.invoke({"request": p["request"]})
        yield prompt_step(prompt_value)
        yield step("model")
        movie = model.with_structured_output(chains.Movie).invoke(prompt_value)
        yield step("schema", result=movie.model_dump())
        return
    prompt_value = chains.EXPLAIN_PROMPT.invoke({"audience": p["audience"], "topic": p["topic"]})
    yield prompt_step(prompt_value)
    yield step("model")
    for chunk in (model | StrOutputParser()).stream(prompt_value):
        yield {"type": "token", "node": "parser", "text": chunk}
    yield step("parser")


def set_inventory(inventory: dict) -> None:
    # shortcut: one shared inventory for every browser tab; fine for a local playground.
    tools_agent.INVENTORY.clear()
    tools_agent.INVENTORY.update({k.lower().strip(): int(v) for k, v in inventory.items()})


def run_tools(model, p: dict) -> Iterator[dict]:
    set_inventory(p["inventory"])
    chosen = [t for t in tools_agent.TOOLS if t.name in p["tools"]]
    agent = tools_agent.build_agent(model, tools=chosen)
    yield from graph_events(
        agent.stream({"messages": [("user", p["question"])]}, stream_mode="updates")
    )


def run_rag(model, p: dict) -> Iterator[dict]:
    docs = [line.strip() for line in p["docs"].splitlines() if line.strip()]
    store = rag.build_store(llm.embeddings(), docs)
    yield step("embed", count=len(docs))
    hits = store.similarity_search_with_score(p["question"], k=int(p["k"]))
    yield step("retrieve", hits=[{"text": d.page_content, "score": round(s, 3)} for d, s in hits])
    prompt_value = rag.PROMPT.invoke(
        {"context": rag.format_docs([d for d, _ in hits]), "question": p["question"]}
    )
    yield prompt_step(prompt_value)
    yield step("model")
    for chunk in (model | StrOutputParser()).stream(prompt_value):
        yield {"type": "token", "node": "model", "text": chunk}


def run_graph(model, p: dict) -> Iterator[dict]:
    graph = graph_basics.build_graph(model, int(p["max_revisions"]), p["rule"])
    yield from graph_events(graph.stream({"topic": p["topic"]}, stream_mode="updates"))


def run_memory(model, p: dict) -> Iterator[dict]:
    thread = p["thread"].strip() or "default"
    MEMORY_THREADS.add(thread)
    agent = tools_agent.build_agent(model, checkpointer=MEMORY_SAVER)
    config = {"configurable": {"thread_id": thread}}
    yield step("memory", loaded=len(agent.get_state(config).values.get("messages", [])))
    yield from graph_events(
        agent.stream({"messages": [("user", p["message"])]}, config, stream_mode="updates")
    )
    counts = {
        t: len(agent.get_state({"configurable": {"thread_id": t}}).values["messages"])
        for t in sorted(MEMORY_THREADS)
    }
    yield {"type": "memory", "threads": counts}


def run_hitl(model, p: dict) -> Iterator[dict]:
    graph = human_in_loop.build_graph(model, checkpointer=HITL_SAVER)
    if "decision" in p:  # second request: the human answered
        config = {"configurable": {"thread_id": p["thread_id"]}}
        yield step("human_review", decision=p["decision"])
        yield from graph_events(
            graph.stream(Command(resume=p["decision"]), config, stream_mode="updates")
        )
        state = graph.get_state(config).values
        yield step("result", status=state.get("status"), draft=state.get("draft"))
        return
    thread_id = uuid.uuid4().hex[:8]
    config = {"configurable": {"thread_id": thread_id}}
    yield from graph_events(
        graph.stream({"request": p["request"]}, config, stream_mode="updates"), thread_id
    )


def run_supervisor(model, p: dict) -> Iterator[dict]:
    graph = supervisor.build_graph(model, int(p["max_handoffs"]))
    yield from graph_events(
        graph.stream({"messages": [("user", p["request"])]}, stream_mode="updates")
    )


RUNNERS = {
    "chains": run_chains,
    "tools": run_tools,
    "rag": run_rag,
    "graph": run_graph,
    "memory": run_memory,
    "hitl": run_hitl,
    "supervisor": run_supervisor,
}


def info() -> dict:
    data = {
        "provider": llm.provider(),
        "model": llm.default_model(),
        "models": [],
        "reachable": True,
    }
    if llm.provider() == "ollama":
        try:
            import ollama

            host = os.getenv("LLM_BASE_URL")
            names = [m.model for m in ollama.Client(host=host).list().models]
            data["models"] = sorted(n for n in names if "embed" not in n)
        except Exception as e:  # noqa: BLE001 - shown in the UI, not fatal
            data.update(reachable=False, error=explain(e))
    return data


def explain(e: Exception) -> str:
    text = f"{type(e).__name__}: {e}"
    if "connect" in text.lower():
        return f"Cannot reach the model server. Start it with `ollama serve`. ({text})"
    if "not found" in text.lower() and llm.provider() == "ollama":
        return f"The model is not installed. Pull it with `ollama pull <model>`. ({text})"
    return text


def events(demo: str, body: dict) -> Iterator[dict]:
    s = body.get("settings", {})
    model = llm.chat_model(
        s.get("model") or None,
        temperature=float(s.get("temperature", 0)),
        reasoning=bool(s.get("reasoning", False)),
    )
    yield from RUNNERS[demo](model, body.get("params", {}))


class Handler(BaseHTTPRequestHandler):
    def send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            page = files("lang_poc").joinpath("static/index.html").read_bytes()
            self.send(200, page, "text/html; charset=utf-8")
        elif self.path == "/api/info":
            self.send(200, json.dumps(info()).encode(), "application/json")
        else:
            self.send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        demo = self.path.removeprefix("/api/run/")
        if demo not in RUNNERS:
            self.send(404, b"unknown demo", "text/plain")
            return
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()  # HTTP/1.0: the body ends when the connection closes

        def emit(event: dict) -> None:
            self.wfile.write((json.dumps(event, default=str) + "\n").encode())
            self.wfile.flush()

        try:
            for event in events(demo, body):
                emit(event)
            emit({"type": "done"})
        except Exception as e:  # noqa: BLE001 - reported to the page, the server keeps running
            emit({"type": "error", "message": explain(e)})

    def log_message(self, format, *args) -> None:  # keep the terminal quiet
        pass


def serve(port: int = 0) -> ThreadingHTTPServer:
    # Bound to localhost only: the page can run models and tools on this machine.
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def run() -> None:
    server = serve(int(os.getenv("LANG_POC_PORT", "8765")))
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"Lang PoC playground on {url}  (Ctrl+C to stop)")
    if os.getenv("LANG_POC_NO_BROWSER") != "1":
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
