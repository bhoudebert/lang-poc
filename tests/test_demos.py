import pytest
from conftest import fake, tool_call
from langchain_core.embeddings import DeterministicFakeEmbedding
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END
from langgraph.types import Command

from lang_poc.cli import DEMOS, main
from lang_poc.demos import chains, graph_basics, human_in_loop, memory_agent, rag, supervisor
from lang_poc.demos.tools_agent import build_agent, calculator, stock_level


@pytest.mark.parametrize(
    ("expr", "want"),
    [("(3 + 4) * 2 ** 3", "56"), ("-2 / 4", "-0.5"), ("1/0", "error: division by zero")],
)
def test_calculator(expr, want):
    assert calculator.invoke({"expression": expr}) == want


def test_calculator_refuses_code():
    assert calculator.invoke({"expression": "__import__('os').getcwd()"}).startswith("error")


def test_stock_level():
    assert stock_level.invoke({"product": " Apples "}) == "42"
    assert "unknown" in stock_level.invoke({"product": "durian"})


def test_explain_chain_returns_text():
    chain = chains.explain_chain(fake("A compiler translates."))
    assert chain.invoke({"audience": "kid", "topic": "compilers"}) == "A compiler translates."


def test_agent_runs_tool_then_answers():
    model = fake(tool_call("calculator", expression="6 * 7"), "It is 42.")
    messages = build_agent(model).invoke({"messages": [("user", "6*7?")]})["messages"]
    assert [m.type for m in messages] == ["human", "ai", "tool", "ai"]
    assert messages[2].content == "42"
    assert messages[-1].text == "It is 42."


def test_rag_retrieves_and_answers():
    store = rag.build_store(DeterministicFakeEmbedding(size=16))
    assert len(store.similarity_search("anything", k=2)) == 2
    assert rag.build_chain(fake("Lyon."), store).invoke("Where?") == "Lyon."


def test_graph_loops_until_approved():
    model = fake("draft 1", "needs rhyme", "draft 2", "APPROVED")
    final = graph_basics.build_graph(model).invoke({"topic": "cats"})
    assert final["draft"] == "draft 2" and final["revisions"] == 2


def test_graph_stops_at_revision_budget():
    model = fake(*["draft", "no"] * graph_basics.MAX_REVISIONS)
    final = graph_basics.build_graph(model).invoke({"topic": "cats"})
    assert final["revisions"] == graph_basics.MAX_REVISIONS


def test_memory_is_per_thread():
    agent = build_agent(fake("hi Alice", "you are Alice", "who?"), checkpointer=InMemorySaver())
    memory_agent.ask(agent, "a", "I'm Alice")
    memory_agent.ask(agent, "a", "who am I?")
    memory_agent.ask(agent, "b", "who am I?")

    def count(thread):
        return len(agent.get_state({"configurable": {"thread_id": thread}}).values["messages"])

    assert (count("a"), count("b")) == (4, 2)


@pytest.mark.parametrize(
    ("decision", "status", "draft"),
    [
        ({"action": "approve"}, "sent (5 chars)", "Hello"),
        ({"action": "edit", "text": "Hi"}, "sent (2 chars)", "Hi"),
        ({"action": "reject"}, "rejected", "Hello"),
    ],
)
def test_human_in_loop_pauses_then_resumes(decision, status, draft):
    graph = human_in_loop.build_graph(fake("Hello"))
    config = {"configurable": {"thread_id": "t"}}
    paused = graph.invoke({"request": "move demo?"}, config)
    assert paused["__interrupt__"][0].value["draft"] == "Hello"
    assert "status" not in paused

    done = graph.invoke(Command(resume=decision), config)
    assert (done["status"], done["draft"]) == (status, draft)


@pytest.mark.parametrize(
    ("text", "route"),
    [("math", "math"), ("<think>writer?</think> Math.", "math"), ("FINISH", END), ("??", END)],
)
def test_parse_route(text, route):
    assert supervisor.parse_route(text) == route


def test_supervisor_delegates_then_finishes():
    model = fake(
        "math",  # supervisor
        tool_call("calculator", expression="17*23+4"),  # math agent
        "395",
        "writer",  # supervisor
        "a haiku with 395",  # writer
        "FINISH",  # supervisor
    )
    messages = supervisor.build_graph(model).invoke({"messages": [("user", "go")]})["messages"]
    assert [m.name for m in messages[1:]] == ["math", "writer"]
    assert messages[-1].text == "[writer report] a haiku with 395"


def test_cli_rejects_unknown_demo():
    with pytest.raises(SystemExit):
        main(["nope"])
    assert set(DEMOS) == {"ui", "chains", "tools", "rag", "graph", "memory", "hitl", "supervisor"}
