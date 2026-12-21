"""Export the advertised input schema before and after a tool change."""

import argparse
import asyncio
import json
from pathlib import Path

from fastmcp import Client, FastMCP


async def export_schema(server: FastMCP, destination: Path) -> None:
    async with Client(server) as client:
        tools = await client.list_tools()

    quote = next(tool for tool in tools if tool.name == "quote")
    destination.write_text(json.dumps(quote.input_schema, indent=2) + "\n", encoding="utf-8")


async def main(output_dir: Path) -> None:
    before = FastMCP("quote-before")
    after = FastMCP("quote-after")

    @before.tool(name="quote")
    def quote_with_default(amount: int, currency: str = "USD") -> str:
        return f"{amount} {currency}"

    @after.tool(name="quote")
    def quote_with_required_currency(amount: int, currency: str) -> str:
        return f"{amount} {currency}"

    output_dir.mkdir(parents=True, exist_ok=True)
    await export_schema(before, output_dir / "before.json")
    await export_schema(after, output_dir / "after.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    asyncio.run(main(parser.parse_args().output_dir))
