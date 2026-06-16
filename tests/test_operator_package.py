import json
from pathlib import Path

from embroidery_mcp.tools.operator_package import create_operator_package_file

ROOT = Path(__file__).resolve().parents[1]


def test_create_operator_package_writes_operator_artifacts(tmp_path: Path) -> None:
    result = create_operator_package_file(
        str(ROOT / "examples" / "simple-text.svg"),
        str(tmp_path),
        ["dst", "pes"],
    )

    assert result["created"] is True
    assert result["errors"] == []
    assert Path(result["artifacts"]["cleaned_svg"]).exists()
    assert Path(result["artifacts"]["preview_png"]).read_bytes().startswith(b"\x89PNG")
    stitch_plan = Path(result["artifacts"]["stitch_plan_svg"]).read_text(encoding="utf-8")
    assert "svg" in stitch_plan[:20]
    assert "__inkstitch_stitch_plan__" in stitch_plan
    assert Path(result["artifacts"]["exports"]["dst"]).read_bytes().startswith(b"LA:")
    assert Path(result["artifacts"]["exports"]["pes"]).stat().st_size > 0
    assert Path(result["artifacts"]["report_md"]).read_text(encoding="utf-8").startswith("# Embroidery Operator Report")

    report_json = json.loads(Path(result["artifacts"]["report_json"]).read_text(encoding="utf-8"))
    assert report_json["created"] is True
    assert report_json["analysis"]["summary"]["candidate_counts"]["fill_candidate"] == 1
