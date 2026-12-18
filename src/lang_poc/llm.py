"""The one place that picks the model.

Every demo calls `chat_model()` / `embeddings()`, so moving from Ollama to a LiteLLM proxy
(or any provider LangChain supports) is an environment change, not a code change:

    LLM_PROVIDER=openai LLM_BASE_URL=http://localhost:4000 OPENAI_API_KEY=sk-... LLM_MODEL=my-alias
"""

import os

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel


def chat_model(**kwargs) -> BaseChatModel:
    provider = os.getenv("LLM_PROVIDER", "ollama")
    base_url = os.getenv("LLM_BASE_URL")
    if base_url:
        kwargs.setdefault("base_url", base_url)
    if provider == "ollama":
        # Thinking models (qwen3, deepseek-r1) otherwise spend minutes reasoning and can leak
        # <think> blocks into the answer. LLM_REASONING=true turns it back on.
        kwargs.setdefault("reasoning", os.getenv("LLM_REASONING", "false").lower() == "true")
    return init_chat_model(
        os.getenv("LLM_MODEL", "qwen3:14b"),
        model_provider=provider,
        temperature=float(os.getenv("LLM_TEMPERATURE", "0")),
        **kwargs,
    )


def embeddings() -> Embeddings:
    kwargs = {}
    base_url = os.getenv("EMBED_BASE_URL") or os.getenv("LLM_BASE_URL")
    if base_url:
        kwargs["base_url"] = base_url
    return init_embeddings(
        os.getenv("EMBED_MODEL", "embeddinggemma"),
        provider=os.getenv("EMBED_PROVIDER", "ollama"),
        **kwargs,
    )
