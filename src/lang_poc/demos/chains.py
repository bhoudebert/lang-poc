"""LangChain basics: prompt | model | parser (LCEL), streaming, and structured output."""

from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from lang_poc.llm import chat_model


class Movie(BaseModel):
    """A movie recommendation."""

    title: str
    year: int
    reason: str = Field(description="One sentence on why it fits the request")


EXPLAIN_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "You explain things to a {audience} in at most three sentences."),
        ("human", "Explain {topic}."),
    ]
)
MOVIE_PROMPT = ChatPromptTemplate.from_messages([("human", "Recommend one movie: {request}")])


def explain_chain(model: BaseChatModel):
    # `|` composes Runnables: the dict from invoke() fills the prompt, the model answers,
    # the parser turns the AIMessage into a plain string.
    return EXPLAIN_PROMPT | model | StrOutputParser()


def movie_chain(model: BaseChatModel):
    # with_structured_output asks the model for JSON matching the schema and returns a Movie.
    return MOVIE_PROMPT | model.with_structured_output(Movie)


def run() -> None:
    model = chat_model()
    chain = explain_chain(model)

    print("== invoke ==")
    print(chain.invoke({"audience": "ten year old", "topic": "how a compiler works"}))

    print("\n== stream (tokens arrive as they are generated) ==")
    for chunk in chain.stream({"audience": "senior engineer", "topic": "vector databases"}):
        print(chunk, end="", flush=True)
    print()

    print("\n== batch (several inputs, run concurrently) ==")
    topics = [{"audience": "chef", "topic": t} for t in ("recursion", "caching")]
    for answer in chain.batch(topics):
        print("-", answer)

    print("\n== structured output ==")
    movie = movie_chain(model).invoke({"request": "a smart sci-fi film about time"})
    print(repr(movie))
