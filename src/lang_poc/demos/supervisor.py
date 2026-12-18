"""Multi-agent: a supervisor routes work to specialist agents until the task is done.

Workers are full sub-agents (the math one has its own tool loop); each reports back to the
supervisor, which uses `Command(goto=...)` to pick the next one or finish.
"""

import re
from typing import Literal

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command

from lang_poc.demos.tools_agent import calculator
from lang_poc.llm import chat_model

WORKERS = {
    "math": "does arithmetic with a calculator",
    "writer": "writes or rewrites text",
}
MAX_HANDOFFS = 4


def parse_route(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).lower()
    for word in re.findall(r"[a-z]+", text):
        if word in WORKERS:
            return word
        if word == "finish":
            return END
    return END


def build_graph(model: BaseChatModel, max_handoffs: int = MAX_HANDOFFS):
    math_agent = create_agent(
        model,
        [calculator],
        system_prompt="Do only the arithmetic part of the request with the calculator. "
        "Reply with the numeric result and nothing else; other workers handle the rest.",
    )
    roster = "\n".join(f"- {name}: {job}" for name, job in WORKERS.items())

    def supervisor(state: MessagesState) -> Command[Literal["math", "writer", "__end__"]]:
        handoffs = sum(isinstance(m, AIMessage) and m.name in WORKERS for m in state["messages"])
        if handoffs >= max_handoffs:
            return Command(goto=END)
        prompt = SystemMessage(
            f"You manage these workers:\n{roster}\n"
            "Read the conversation, including the workers' reports so far. Reply with ONE word: "
            "the worker who should act next, or FINISH when every part of the user's request "
            "is done. Never send a worker a part it already reported."
        )
        return Command(goto=parse_route(model.invoke([prompt, *state["messages"]]).text))

    def report(name: str, text: str) -> Command:
        # Most providers drop `name`, so say in the content too who is reporting.
        msg = AIMessage(f"[{name} report] {text}", name=name)
        return Command(goto="supervisor", update={"messages": [msg]})

    def math(state: MessagesState) -> Command[Literal["supervisor"]]:
        result = math_agent.invoke({"messages": state["messages"]})
        return report("math", result["messages"][-1].text)

    def writer(state: MessagesState) -> Command[Literal["supervisor"]]:
        sys = SystemMessage("You are a writer. Do the writing part of the request.")
        return report("writer", model.invoke([sys, *state["messages"]]).text)

    graph = StateGraph(MessagesState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("math", math)
    graph.add_node("writer", writer)
    graph.add_edge(START, "supervisor")
    return graph.compile()


def run() -> None:
    graph = build_graph(chat_model())
    request = "Compute 17 * 23 + 4, then write a haiku that contains the result."
    print("user:", request)
    for step in graph.stream({"messages": [("user", request)]}, stream_mode="updates"):
        for node, update in step.items():
            if update and update.get("messages"):
                print("\n" + update["messages"][-1].text)
            else:
                print(f"[{node}] routing...")
