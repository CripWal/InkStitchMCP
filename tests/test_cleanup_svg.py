from pathlib import Path
from xml.etree import ElementTree

from embroidery_mcp.tools.cleanup_svg import cleanup_svg_file

ROOT = Path(__file__).resolve().parents[1]


def test_cleanup_svg_removes_unsupported_elements(tmp_path: Path) -> None:
    output_path = tmp_path / "cleaned.svg"

    result = cleanup_svg_file(str(ROOT / "examples" / "cleanup-source.svg"), str(output_path))

    assert result["cleaned"] is True
    assert result["errors"] == []
    assert result["output_path"] == str(output_path)
    assert set(result["removed_elements"]) == {
        "metadata",
        "title",
        "desc",
        "script",
        "foreignObject",
        "g",
    }

    root = ElementTree.parse(output_path).getroot()
    tags = {_local_name(element.tag) for element in root.iter()}
    assert "script" not in tags
    assert "foreignObject" not in tags
    assert "metadata" not in tags
    assert "rect" in tags


def test_cleanup_svg_rejects_invalid_input() -> None:
    result = cleanup_svg_file(str(ROOT / "examples" / "invalid.svg"))

    assert result["cleaned"] is False
    assert result["errors"]
    assert result["errors"][0].startswith("Invalid XML:")


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag
