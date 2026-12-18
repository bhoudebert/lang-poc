"""Tools and a tool-calling agent built with LangChain's `create_agent` (a LangGraph loop)."""

import ast
import operator

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import tool

from lang_poc.llm import chat_model

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError(f"unsupported expression: {ast.dump(node)}")


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression such as '(3 + 4) * 2 ** 3'."""
    # The model writes the input: never eval() it, walk a restricted AST instead.
    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except (ValueError, SyntaxError, ZeroDivisionError) as e:
        return f"error: {e}"


INVENTORY = {"apples": 42, "pears": 7, "kiwis": 0}


@tool
def stock_level(product: str) -> str:
    """Return how many units of a product are in stock."""
    count = INVENTORY.get(product.lower().strip())
    return f"unknown product {product!r}" if count is None else str(count)


TOOLS = [calculator, stock_level]


def build_agent(model: BaseChatModel, checkpointer=None, tools=TOOLS):
    return create_agent(
        model,
        tools,
        system_prompt="You are a shop assistant. Look up stock with stock_level and do every arithmetic step with calculator; never compute in your head.",
        checkpointer=checkpointer,
    )


def run() -> None:
    agent = build_agent(chat_model())
    question = "How many apples and pears do we have together, and what is that total raised to the power 1.7?"
    print("Q:", question)
    # stream_mode="updates" yields one event per graph step: watch the model call tools.
    for step in agent.stream({"messages": [("user", question)]}, stream_mode="updates"):
        for node, update in step.items():
            for msg in update["messages"]:
                if getattr(msg, "tool_calls", None):
                    for call in msg.tool_calls:
                        print(f"[{node}] calls {call['name']}({call['args']})")
                elif msg.type == "tool":
                    print(f"[{node}] {msg.name} -> {msg.content}")
                else:
                    print(f"[{node}] {msg.content}")
