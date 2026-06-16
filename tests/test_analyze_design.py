from pathlib import Path

from embroidery_mcp.tools.analyze_design import analyze_design_file

ROOT = Path(__file__).resolve().parents[1]


def test_analyze_design_classifies_stitch_candidates() -> None:
    result = analyze_design_file(str(ROOT / "examples" / "simple-text.svg"))

    assert result["analyzed"] is True
    assert result["errors"] == []
    assert result["summary"]["candidate_counts"]["fill_candidate"] == 1
    assert result["summary"]["candidate_counts"]["running_candidate"] == 1
    assert result["summary"]["color_sequence"] == ["#1f77b4", "#111111", "#d62728"]
    assert any("filled regions" in item for item in result["recommendations"])


def test_analyze_design_reports_invalid_svg() -> None:
    result = analyze_design_file(str(ROOT / "examples" / "invalid.svg"))

    assert result["analyzed"] is False
    assert result["errors"]
