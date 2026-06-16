from pathlib import Path

from embroidery_mcp.tools.inkstitch import export_embroidery_file, generate_preview_file

ROOT = Path(__file__).resolve().parents[1]


def test_generate_preview_writes_png(tmp_path: Path) -> None:
    output_path = tmp_path / "preview.png"

    result = generate_preview_file(str(ROOT / "examples" / "simple-text.svg"), str(output_path))

    assert result["generated"] is True
    assert result["errors"] == []
    assert output_path.read_bytes().startswith(b"\x89PNG")


def test_export_embroidery_writes_dst(tmp_path: Path) -> None:
    output_path = tmp_path / "simple-text.dst"

    result = export_embroidery_file(
        str(ROOT / "examples" / "simple-text.svg"),
        str(output_path),
        "dst",
    )

    assert result["exported"] is True
    assert result["errors"] == []
    assert output_path.read_bytes().startswith(b"LA:")


def test_export_embroidery_rejects_unsupported_format(tmp_path: Path) -> None:
    result = export_embroidery_file(
        str(ROOT / "examples" / "simple-text.svg"),
        str(tmp_path / "simple-text.xyz"),
        "xyz",
    )

    assert result["exported"] is False
    assert result["errors"] == ["Unsupported export format: xyz."]
