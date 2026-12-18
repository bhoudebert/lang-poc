from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class FakeModel(GenericFakeChatModel):
    """Replays scripted replies; accepts tools so agents can be built on it."""

    def bind_tools(self, tools, **kwargs):
        return self


def fake(*replies: str | AIMessage) -> FakeModel:
    return FakeModel(
        messages=iter([r if isinstance(r, AIMessage) else AIMessage(r) for r in replies])
    )


def tool_call(name: str, **args) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"call_{name}"}])
