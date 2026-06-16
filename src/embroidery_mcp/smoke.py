import asyncio
import json
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def _run() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    params = StdioServerParameters(
        command="/Users/chrisgutierrez/.local/bin/uv",
        args=["--directory", str(repo_root), "run", "embroidery-mcp"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            validate_result = await session.call_tool(
                "validate_svg",
                {"path": str(repo_root / "examples" / "simple-text.svg")},
            )
            simulate_result = await session.call_tool(
                "simulate_design",
                {"path": str(repo_root / "examples" / "simple-text.svg")},
            )
            environment_result = await session.call_tool("check_environment", {})

    print(
        json.dumps(
            {
                "tools": tool_names,
                "validate_svg": json.loads(validate_result.content[0].text),
                "simulate_design": json.loads(simulate_result.content[0].text),
                "check_environment": json.loads(environment_result.content[0].text),
            },
            indent=2,
        )
    )


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
