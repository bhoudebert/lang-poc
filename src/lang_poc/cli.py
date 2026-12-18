"""`lang-poc <demo>`: run one demo against the configured model."""

import argparse
import importlib

# name -> (module in lang_poc, what it shows)
DEMOS = {
    "ui": ("web", "Open the visual playground in your browser (start here)"),
    "chains": (
        "demos.chains",
        "LangChain: prompt | model | parser, streaming, batch, structured output",
    ),
    "tools": ("demos.tools_agent", "LangChain: tools and a tool-calling agent"),
    "rag": ("demos.rag", "LangChain: embeddings, vector store, retrieval-augmented answers"),
    "graph": ("demos.graph_basics", "LangGraph: state, nodes, conditional edges, a bounded loop"),
    "memory": ("demos.memory_agent", "LangGraph: checkpointer memory per thread"),
    "hitl": ("demos.human_in_loop", "LangGraph: human-in-the-loop with interrupt and resume"),
    "supervisor": ("demos.supervisor", "LangGraph: supervisor routing to specialist agents"),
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
    importlib.import_module(f"lang_poc.{DEMOS[args.demo][0]}").run()


if __name__ == "__main__":
    main()
