from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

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
    svg_text = output_path.read_text(encoding="utf-8")
    root = ElementTree.parse(output_path).getroot()
    assert _local_name(root.tag) == "svg"
    assert result["vectorization_mode"] == "vtracer"
    assert result["engine"] == "vtracer"
    assert result["paths"] > 0
    assert result["layers"] > 0
    assert result["rectangles"] == 0
    assert "<path " in svg_text
    assert 'inkscape:groupmode="layer"' in svg_text


def test_vectorize_image_writes_linework_layer_after_fills(tmp_path: Path) -> None:
    input_path = tmp_path / "outlined-logo.png"
    image = Image.new("RGBA", (80, 80), (255, 255, 255, 255))
    for x in range(18, 62):
        for y in range(18, 62):
            image.putpixel((x, y), (230, 170, 120, 255))
    for x in range(15, 65):
        for y in range(15, 19):
            image.putpixel((x, y), (50, 50, 50, 255))
        for y in range(61, 65):
            image.putpixel((x, y), (50, 50, 50, 255))
    for y in range(15, 65):
        for x in range(15, 19):
            image.putpixel((x, y), (50, 50, 50, 255))
        for x in range(61, 65):
            image.putpixel((x, y), (50, 50, 50, 255))
    image.save(input_path)

    output_path = tmp_path / "outlined-logo.svg"
    result = vectorize_image_file(
        str(input_path),
        str(output_path),
        max_colors=3,
        max_dimension=80,
        vectorization_mode="artwork",
    )

    svg_text = output_path.read_text(encoding="utf-8")
    assert result["vectorized"] is True
    assert result["vectorization_mode"] == "artwork"
    assert result["fill_paths"] > 0
    assert result["linework_paths"] > 0
    assert 'inkscape:label="linework"' in svg_text
    assert svg_text.rfind('inkscape:label="linework"') > svg_text.find('inkscape:label="fill ')


def test_vectorize_image_keeps_contour_mode(tmp_path: Path) -> None:
    output_path = tmp_path / "simple-logo.svg"

    result = vectorize_image_file(
        str(ROOT / "examples" / "simple-logo.png"),
        str(output_path),
        max_colors=3,
        max_dimension=48,
        vectorization_mode="contours",
    )

    assert result["vectorized"] is True
    assert result["vectorization_mode"] == "contours"
    assert result["paths"] > 0
    assert result["rectangles"] == 0


def test_vectorize_image_keeps_rectangle_mode(tmp_path: Path) -> None:
    output_path = tmp_path / "simple-logo.svg"

    result = vectorize_image_file(
        str(ROOT / "examples" / "simple-logo.png"),
        str(output_path),
        max_colors=3,
        max_dimension=48,
        vectorization_mode="rectangles",
    )

    svg_text = output_path.read_text(encoding="utf-8")
    assert result["vectorized"] is True
    assert result["vectorization_mode"] == "rectangles"
    assert result["rectangles"] > 0
    assert result["paths"] == 0
    assert "<rect " in svg_text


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
    assert result["vectorized"]["vectorization_mode"] == "vtracer"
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


def test_vectorize_image_rejects_background_only_image(tmp_path: Path) -> None:
    input_path = tmp_path / "blank.png"
    Image.new("RGBA", (40, 40), (255, 255, 255, 255)).save(input_path)

    result = vectorize_image_file(str(input_path), max_dimension=40)

    assert result["vectorized"] is False
    assert result["errors"] == ["No visible foreground pixels found after background removal."]


def test_vectorize_image_removes_tiny_regions(tmp_path: Path) -> None:
    input_path = tmp_path / "speck.png"
    image = Image.new("RGBA", (50, 50), (255, 255, 255, 255))
    image.putpixel((10, 10), (0, 0, 0, 255))
    for x in range(25, 40):
        for y in range(25, 40):
            image.putpixel((x, y), (0, 0, 0, 255))
    image.save(input_path)

    result = vectorize_image_file(
        str(input_path),
        str(tmp_path / "speck.svg"),
        max_colors=2,
        max_dimension=50,
        min_region_area=4,
        merge_close_regions=False,
        vectorization_mode="contours",
    )

    assert result["vectorized"] is True
    assert result["vectorization_mode"] == "contours"
    assert result["removed_small_regions"] == 1


def test_vectorize_image_rejects_unknown_mode(tmp_path: Path) -> None:
    result = vectorize_image_file(
        str(ROOT / "examples" / "simple-logo.png"),
        vectorization_mode="bezier",
    )

    assert result["vectorized"] is False
    assert result["errors"] == ["vectorization_mode must be one of: vtracer, artwork, contours, rectangles."]


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag
