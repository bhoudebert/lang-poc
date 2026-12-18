"""Human in the loop: `interrupt()` pauses the graph, `Command(resume=...)` continues it.

The pause survives because the checkpointer saved the state: the resume could come from
another process, a web request, or hours later.
"""

from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from lang_poc.llm import chat_model


class State(TypedDict, total=False):
    request: str
    draft: str
    status: str


def build_graph(model: BaseChatModel, checkpointer=None):
    def draft(state: State) -> State:
        reply = model.invoke(
            f"Write a three-sentence polite email answering: {state['request']}. Email only."
        )
        return {"draft": reply.text}

    def human_review(state: State) -> Command[Literal["send", "__end__"]]:
        # Execution stops here; the value passed to resume comes back as `decision`.
        decision = interrupt({"draft": state["draft"], "question": "approve, edit or reject?"})
        if decision["action"] == "reject":
            return Command(goto=END, update={"status": "rejected"})
        if decision["action"] == "edit":
            return Command(goto="send", update={"draft": decision["text"]})
        return Command(goto="send")

    def send(state: State) -> State:
        return {"status": f"sent ({len(state['draft'])} chars)"}

    graph = StateGraph(State)
    graph.add_node("draft", draft)
    graph.add_node("human_review", human_review)
    graph.add_node("send", send)
    graph.add_edge(START, "draft")
    graph.add_edge("draft", "human_review")
    graph.add_edge("send", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())


def run() -> None:
    graph = build_graph(chat_model())
    config = {"configurable": {"thread_id": "email-1"}}
    result = graph.invoke({"request": "Can we move Friday's demo to Monday?"}, config)

    pending = result["__interrupt__"][0].value
    print("Draft:\n" + pending["draft"])
    choice = input("\n[a]pprove / [e]dit / [r]eject? ").strip().lower()[:1]
    if choice == "e":
        decision = {"action": "edit", "text": input("New text: ")}
    else:
        decision = {"action": "reject" if choice == "r" else "approve"}

    result = graph.invoke(Command(resume=decision), config)
    print("\nStatus:", result["status"])
