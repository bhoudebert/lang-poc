"""`lang-poc <demo>`: run one demo against the configured model."""

import argparse
import importlib

# name -> (module in lang_poc.demos, what it shows)
DEMOS = {
    "chains": ("chains", "LangChain: prompt | model | parser, streaming, batch, structured output"),
    "tools": ("tools_agent", "LangChain: tools and a tool-calling agent"),
    "rag": ("rag", "LangChain: embeddings, vector store, retrieval-augmented answers"),
    "graph": ("graph_basics", "LangGraph: state, nodes, conditional edges, a bounded loop"),
    "memory": ("memory_agent", "LangGraph: checkpointer memory per thread"),
    "hitl": ("human_in_loop", "LangGraph: human-in-the-loop with interrupt and resume"),
    "supervisor": ("supervisor", "LangGraph: supervisor routing to specialist agents"),
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="lang-poc",
        description="LangChain / LangGraph demos.",
        epilog="\n".join(f"  {k:<11}{desc}" for k, (_, desc) in DEMOS.items()),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("demo", choices=DEMOS)
    args = parser.parse_args(argv)
    importlib.import_module(f"lang_poc.demos.{DEMOS[args.demo][0]}").run()


if __name__ == "__main__":
    main()
