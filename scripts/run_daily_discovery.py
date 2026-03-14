#!/usr/bin/env python3
"""Run the daily research discovery pipeline."""

import anyio

from egeria.pipelines.daily_discovery import run_daily_discovery


async def main() -> None:
    result = await run_daily_discovery()
    print(result)


if __name__ == "__main__":
    anyio.run(main)
