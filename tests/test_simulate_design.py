from pathlib import Path

from embroidery_mcp.tools.simulate_design import simulate_design_file

ROOT = Path(__file__).resolve().parents[1]


def test_simulate_design_returns_readiness_report() -> None:
    result = simulate_design_file(str(ROOT / "examples" / "simple-text.svg"))

    assert result["ready"] is False
    assert result["errors"] == []
    assert result["estimated_stitches"] == 2050
    assert result["color_sequence"] == ["#1f77b4", "#111111", "#d62728"]
    assert result["stats"]["stitchable_elements"] == 2
    assert result["stats"]["open_paths"] == 1
    assert any("Review open paths" in item for item in result["recommendations"])


def test_simulate_design_reports_validation_errors() -> None:
    result = simulate_design_file(str(ROOT / "examples" / "invalid.svg"))

    assert result["ready"] is False
    assert result["estimated_stitches"] == 0
    assert result["errors"]
    assert result["recommendations"] == ["Fix SVG validation errors before simulation."]
