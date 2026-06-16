from mcp.server.fastmcp import FastMCP

from embroidery_mcp.tools.validate_svg import validate_svg_file

mcp = FastMCP("embroidery-mcp")


@mcp.tool()
def validate_svg(path: str) -> dict[str, object]:
    """Validate an SVG for early embroidery-readiness issues."""
    return validate_svg_file(path).to_dict()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
