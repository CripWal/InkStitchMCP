import asyncio
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image, ImageDraw


async def _run() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "embroidery_mcp.server"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = [tool.name for tool in tools.tools]
            with TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                sample_path = str(_write_sample_svg(tmp_path / "simple-text.svg"))
                image_path = str(_write_sample_png(tmp_path / "simple-logo.png"))
                preview_path = str(Path(tmpdir) / "simple-text.png")
                dst_path = str(Path(tmpdir) / "simple-text.dst")
                package_dir = str(Path(tmpdir) / "operator-package")
                image_package_dir = str(Path(tmpdir) / "image-operator-package")
                validate_result = await session.call_tool("validate_svg", {"path": sample_path})
                simulate_result = await session.call_tool("simulate_design", {"path": sample_path})
                analyze_result = await session.call_tool("analyze_design", {"path": sample_path})
                environment_result = await session.call_tool("check_environment", {})
                preview_result = await session.call_tool(
                    "generate_preview",
                    {"path": sample_path, "output_path": preview_path},
                )
                stitch_plan_result = await session.call_tool(
                    "generate_stitch_plan",
                    {"path": sample_path, "output_path": str(Path(tmpdir) / "simple-text.stitch-plan.svg")},
                )
                export_result = await session.call_tool(
                    "export_embroidery",
                    {"path": sample_path, "output_path": dst_path, "file_format": "dst"},
                )
                package_result = await session.call_tool(
                    "create_operator_package",
                    {"path": sample_path, "output_dir": package_dir, "formats": ["dst", "pes"]},
                )
                image_package_result = await session.call_tool(
                    "create_image_operator_package",
                    {
                        "path": image_path,
                        "output_dir": image_package_dir,
                        "formats": ["dst", "pes"],
                        "max_colors": 3,
                        "max_dimension": 48,
                    },
                )

    print(
        json.dumps(
            {
                "tools": tool_names,
                "validate_svg": json.loads(validate_result.content[0].text),
                "simulate_design": json.loads(simulate_result.content[0].text),
                "analyze_design": json.loads(analyze_result.content[0].text),
                "check_environment": json.loads(environment_result.content[0].text),
                "generate_preview": json.loads(preview_result.content[0].text),
                "generate_stitch_plan": json.loads(stitch_plan_result.content[0].text),
                "export_embroidery": json.loads(export_result.content[0].text),
                "create_operator_package": json.loads(package_result.content[0].text),
                "create_image_operator_package": json.loads(image_package_result.content[0].text),
            },
            indent=2,
        )
    )


def main() -> None:
    asyncio.run(_run())


def _write_sample_svg(path: Path) -> Path:
    path.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="80" viewBox="0 0 100 80">
  <rect x="10" y="10" width="80" height="40" fill="#1f77b4" stroke="#111111"/>
  <path d="M 20 65 L 80 65" stroke="#d62728" fill="none"/>
</svg>
""",
        encoding="utf-8",
    )
    return path


def _write_sample_png(path: Path) -> Path:
    image = Image.new("RGBA", (48, 48), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, 30, 30), fill=(31, 119, 180, 255))
    draw.ellipse((22, 18, 40, 38), fill=(214, 39, 40, 255))
    image.save(path)
    return path


if __name__ == "__main__":
    main()
