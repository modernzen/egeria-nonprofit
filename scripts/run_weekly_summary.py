#!/usr/bin/env python3
"""Run the weekly research summary pipeline."""

import anyio

from egeria.pipelines.weekly_summary import run_weekly_summary


async def main() -> None:
    result = await run_weekly_summary()
    print(result)


if __name__ == "__main__":
    anyio.run(main)
