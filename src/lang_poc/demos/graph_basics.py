"""LangGraph from scratch: typed state, nodes, a conditional edge, and a bounded loop.

START -> write -> review --approved or out of budget--> END
            ^         |
            +--revise-+
"""

from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from lang_poc.llm import chat_model

MAX_REVISIONS = 3
EDITOR_RULE = "the poem rhymes and mentions the topic"


class State(TypedDict, total=False):
    topic: str
    draft: str
    feedback: str
    revisions: int


def build_graph(model: BaseChatModel, max_revisions: int = MAX_REVISIONS, rule: str = EDITOR_RULE):
    # A node is a function: it reads the state and returns only the keys it changes.
    def write(state: State) -> State:
        ask = f"Write a two-line poem about {state['topic']}. Reply with the poem only."
        if state.get("feedback"):
            ask += f"\nPrevious draft:\n{state['draft']}\nApply this feedback: {state['feedback']}"
        return {"draft": model.invoke(ask).text, "revisions": state.get("revisions", 0) + 1}

    def review(state: State) -> State:
        verdict = model.invoke(
            f"You are a strict poetry editor. The topic is '{state['topic']}'. If {rule}, "
            "reply exactly APPROVED. Otherwise reply with one short sentence of feedback."
            f"\n\n{state['draft']}"
        ).text
        return {"feedback": verdict.strip()}

    # An edge function picks the next node from the state.
    def route(state: State) -> str:
        if "APPROVED" in state["feedback"] or state["revisions"] >= max_revisions:
            return END
        return "write"

    graph = StateGraph(State)
    graph.add_node("write", write)
    graph.add_node("review", review)
    graph.add_edge(START, "write")
    graph.add_edge("write", "review")
    graph.add_conditional_edges("review", route, ["write", END])
    return graph.compile()


def run() -> None:
    graph = build_graph(chat_model())
    print(graph.get_graph().draw_mermaid())
    for step in graph.stream({"topic": "a cat debugging code"}, stream_mode="updates"):
        for node, update in step.items():
            print(f"--- {node} ---")
            for key, value in update.items():
                print(f"{key}: {value}")
