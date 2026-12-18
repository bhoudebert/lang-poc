import json
import threading
import urllib.request

import pytest
from conftest import fake, tool_call

from lang_poc import web


@pytest.fixture
def server(monkeypatch):
    replies = []
    monkeypatch.setattr(web.llm, "chat_model", lambda *a, **k: fake(*replies))
    srv = web.serve()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}", replies
    srv.shutdown()


def run(url: str, demo: str, params: dict) -> list[dict]:
    body = json.dumps({"params": params, "settings": {}}).encode()
    req = urllib.request.Request(f"{url}/api/run/{demo}", body, method="POST")
    with urllib.request.urlopen(req) as res:
        return [json.loads(line) for line in res.read().splitlines()]


def test_page_is_served(server):
    url, _ = server
    with urllib.request.urlopen(url) as res:
        assert b"Lang PoC playground" in res.read()


def test_graph_streams_each_step(server):
    url, replies = server
    replies += ["draft 1", "too long", "draft 2", "APPROVED"]
    events = run(url, "graph", {"topic": "cats", "rule": "it rhymes", "max_revisions": 3})
    assert [e.get("node") for e in events] == ["write", "review", "write", "review", None]
    assert events[2]["update"]["draft"] == "draft 2"
    assert events[-1] == {"type": "done"}


def test_tools_uses_the_inventory_and_tool_choice(server):
    url, replies = server
    replies += [tool_call("stock_level", product="apples"), "You have 1000."]
    events = run(
        url,
        "tools",
        {"question": "apples?", "tools": ["stock_level"], "inventory": {"apples": 1000}},
    )
    tool_msg = events[1]["update"]["messages"][0]
    assert (tool_msg["name"], tool_msg["text"]) == ("stock_level", "1000")


def test_hitl_pauses_then_resumes(server):
    url, replies = server
    replies += ["Dear Sam"]
    paused = run(url, "hitl", {"request": "move demo?"})
    interrupt = next(e for e in paused if e["type"] == "interrupt")
    assert interrupt["value"]["draft"] == "Dear Sam"

    decision = {"action": "edit", "text": "Hi"}
    resumed = run(url, "hitl", {"thread_id": interrupt["thread_id"], "decision": decision})
    result = next(e for e in resumed if e.get("node") == "result")
    assert (result["status"], result["draft"]) == ("sent (2 chars)", "Hi")


def test_errors_are_reported_not_raised(server):
    url, _ = server
    events = run(url, "rag", {"docs": "", "question": "?", "k": 1})
    assert events[-1] == {
        "type": "error",
        "message": "ValueError: Add at least one document to search.",
    }
