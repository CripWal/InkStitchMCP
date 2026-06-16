from mcp.server.fastmcp import FastMCP

from embroidery_mcp.tools.cleanup_svg import cleanup_svg_file
from embroidery_mcp.tools.validate_svg import validate_svg_file

mcp = FastMCP("embroidery-mcp")


@mcp.tool()
def validate_svg(path: str) -> dict[str, object]:
    """Validate an SVG for early embroidery-readiness issues."""
    return validate_svg_file(path).to_dict()


@mcp.tool()
def cleanup_svg(path: str, output_path: str | None = None) -> dict[str, object]:
    """Clean unsupported SVG elements and write an embroidery-friendlier SVG."""
    return cleanup_svg_file(path, output_path)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
