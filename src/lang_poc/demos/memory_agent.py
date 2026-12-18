"""Short-term memory: a checkpointer saves the graph state per `thread_id`."""

from langgraph.checkpoint.memory import InMemorySaver

from lang_poc.demos.tools_agent import build_agent
from lang_poc.llm import chat_model


def ask(agent, thread: str, text: str) -> str:
    config = {"configurable": {"thread_id": thread}}
    return agent.invoke({"messages": [("user", text)]}, config)["messages"][-1].text


def run() -> None:
    # InMemorySaver lives in this process; swap for SqliteSaver/PostgresSaver to persist.
    agent = build_agent(chat_model(), checkpointer=InMemorySaver())
    turns = [
        ("alice", "Hi, I'm Alice and I only sell pears."),
        ("alice", "What's my name, and how many units of my product are in stock?"),
        ("bob", "What's my name?"),  # a new thread starts empty
    ]
    for thread, text in turns:
        print(f"[{thread}] user: {text}")
        print(f"[{thread}] agent: {ask(agent, thread, text)}\n")

    state = agent.get_state({"configurable": {"thread_id": "alice"}})
    print(f"thread 'alice' holds {len(state.values['messages'])} messages")
