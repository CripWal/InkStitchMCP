import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory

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
            sample_path = str(repo_root / "examples" / "simple-text.svg")
            with TemporaryDirectory() as tmpdir:
                preview_path = str(Path(tmpdir) / "simple-text.png")
                dst_path = str(Path(tmpdir) / "simple-text.dst")
                validate_result = await session.call_tool("validate_svg", {"path": sample_path})
                simulate_result = await session.call_tool("simulate_design", {"path": sample_path})
                environment_result = await session.call_tool("check_environment", {})
                preview_result = await session.call_tool(
                    "generate_preview",
                    {"path": sample_path, "output_path": preview_path},
                )
                export_result = await session.call_tool(
                    "export_embroidery",
                    {"path": sample_path, "output_path": dst_path, "file_format": "dst"},
                )

    print(
        json.dumps(
            {
                "tools": tool_names,
                "validate_svg": json.loads(validate_result.content[0].text),
                "simulate_design": json.loads(simulate_result.content[0].text),
                "check_environment": json.loads(environment_result.content[0].text),
                "generate_preview": json.loads(preview_result.content[0].text),
                "export_embroidery": json.loads(export_result.content[0].text),
            },
            indent=2,
        )
    )


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
