"""CLI entrypoint for Egeria Nonprofit."""

from __future__ import annotations

import sys

import anyio

from egeria.orchestrator import run_query, run_interactive


def main() -> None:
    """Run Egeria — interactive mode or single query."""
    if len(sys.argv) > 1:
        # Single query mode: egeria "Find papers on RLHF"
        prompt = " ".join(sys.argv[1:])
        result = anyio.run(run_query, prompt)
        print(result)
    else:
        # Interactive mode
        anyio.run(run_interactive)


if __name__ == "__main__":
    main()
