from pathlib import Path

from embroidery_mcp.tools.validate_svg import validate_svg_file

ROOT = Path(__file__).resolve().parents[1]


def test_validate_svg_accepts_basic_svg() -> None:
    result = validate_svg_file(str(ROOT / "examples" / "simple-text.svg"))

    assert result.valid is True
    assert result.errors == []
    assert result.stats.elements == 3
    assert result.stats.paths == 1
    assert result.stats.shapes == 2
    assert result.stats.colors == 3
    assert any("Path appears open" in warning for warning in result.warnings)


def test_validate_svg_rejects_missing_file() -> None:
    result = validate_svg_file(str(ROOT / "examples" / "missing.svg"))

    assert result.valid is False
    assert result.errors == [f"File not found: {ROOT / 'examples' / 'missing.svg'}"]


def test_validate_svg_rejects_invalid_xml() -> None:
    result = validate_svg_file(str(ROOT / "examples" / "invalid.svg"))

    assert result.valid is False
    assert result.errors
    assert result.errors[0].startswith("Invalid XML:")
