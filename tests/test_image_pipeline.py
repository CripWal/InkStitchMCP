from pathlib import Path
from xml.etree import ElementTree

from embroidery_mcp.tools.image_pipeline import (
    create_image_operator_package_file,
    vectorize_image_file,
)

ROOT = Path(__file__).resolve().parents[1]


def test_vectorize_image_writes_layered_svg(tmp_path: Path) -> None:
    output_path = tmp_path / "simple-logo.svg"

    result = vectorize_image_file(
        str(ROOT / "examples" / "simple-logo.png"),
        str(output_path),
        max_colors=3,
        max_dimension=48,
    )

    assert result["vectorized"] is True
    assert result["errors"] == []
    assert output_path.exists()
    root = ElementTree.parse(output_path).getroot()
    assert _local_name(root.tag) == "svg"
    assert result["rectangles"] > 0
    assert len(result["colors"]) <= 3


def test_create_image_operator_package_writes_outputs(tmp_path: Path) -> None:
    result = create_image_operator_package_file(
        str(ROOT / "examples" / "simple-logo.png"),
        str(tmp_path),
        ["dst", "pes"],
        max_colors=3,
        max_dimension=48,
    )

    assert result["created"] is True
    assert result["errors"] == []
    assert result["vectorized"]["vectorized"] is True
    assert Path(result["artifacts"]["cleaned_svg"]).exists()
    assert Path(result["artifacts"]["preview_png"]).read_bytes().startswith(b"\x89PNG")
    assert Path(result["artifacts"]["exports"]["dst"]).read_bytes().startswith(b"LA:")
    assert Path(result["artifacts"]["exports"]["pes"]).stat().st_size > 0
    assert Path(result["artifacts"]["report_md"]).exists()


def test_vectorize_image_rejects_unsupported_format(tmp_path: Path) -> None:
    input_path = tmp_path / "notes.txt"
    input_path.write_text("not an image", encoding="utf-8")

    result = vectorize_image_file(str(input_path))

    assert result["vectorized"] is False
    assert result["errors"] == ["Unsupported image format: .txt"]


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag
