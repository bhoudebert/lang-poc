"""Retrieval-augmented generation: embed documents, retrieve the relevant ones, answer from them."""

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.vectorstores import InMemoryVectorStore

from lang_poc.llm import chat_model, embeddings

# Facts the model cannot know, so a correct answer proves retrieval worked.
DOCS = [
    "Zorblax Corp was founded in 2019 in Lyon by Ada Morel and Tom Kuzik.",
    "Zorblax's main product is Quillfeather, a note-taking app for field biologists.",
    "Quillfeather syncs over LoRa radio when there is no mobile network.",
    "Zorblax employees get every second Friday off, called 'Fern Friday'.",
    "The Zorblax office cat is named Pixel and is officially the head of security.",
]

PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Answer only from the context. If it is not there, say you don't know.\n\n"
                "Context:\n{context}"
            ),
        ),
        ("human", "{question}"),
    ]
)


def build_store(embedder: Embeddings, docs: list[str] = DOCS) -> InMemoryVectorStore:
    if not docs:
        raise ValueError("Add at least one document to search.")
    return InMemoryVectorStore.from_documents([Document(d) for d in docs], embedder)


def format_docs(docs: list[Document]) -> str:
    return "\n".join(f"- {d.page_content}" for d in docs)


def build_chain(model: BaseChatModel, store: InMemoryVectorStore, k: int = 2):
    retriever = store.as_retriever(search_kwargs={"k": k})
    return (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | PROMPT
        | model
        | StrOutputParser()
    )


def run() -> None:
    store = build_store(embeddings())
    chain = build_chain(chat_model(), store)
    for q in (
        "Who founded Zorblax and where?",
        "How does Quillfeather sync without network?",
        "What is the CEO's salary?",
    ):
        hits = store.similarity_search(q, k=2)
        print(f"Q: {q}\n   retrieved: {[d.page_content[:40] + '...' for d in hits]}")
        print(f"A: {chain.invoke(q)}\n")
