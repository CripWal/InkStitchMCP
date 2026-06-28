from __future__ import annotations

from collections import Counter
import json
import multiprocessing
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from PIL import Image
import vtracer

SVG_NS = "http://www.w3.org/2000/svg"
INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"
XLINK_NS = "http://www.w3.org/1999/xlink"

ET.register_namespace("", SVG_NS)
ET.register_namespace("inkscape", INKSCAPE_NS)
ET.register_namespace("xlink", XLINK_NS)


def vectorize_with_vtracer(
    input_path: Path,
    destination: Path,
    max_dimension: int,
    remove_background: bool,
    background_tolerance: int,
    hierarchical: str = "stacked",
    curve_mode: str = "spline",
    filter_speckle: int = 8,
    color_precision: int = 6,
    layer_difference: int = 16,
    corner_threshold: int = 60,
    length_threshold: float = 4.0,
    max_iterations: int = 10,
    splice_threshold: int = 45,
    path_precision: int = 3,
) -> dict[str, object]:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="embroidery-mcp-vtracer-") as temporary_directory:
        prepared_path = Path(temporary_directory) / "prepared.png"
        image_size = _prepare_image(
            input_path,
            prepared_path,
            max_dimension,
            remove_background,
            background_tolerance,
        )
        _run_vtracer(
            prepared_path,
            destination,
            hierarchical,
            curve_mode,
            filter_speckle,
            color_precision,
            layer_difference,
            corner_threshold,
            length_threshold,
            max_iterations,
            splice_threshold,
            path_precision,
        )

    metrics = _normalize_vtracer_svg(destination, input_path.name)
    if not metrics["paths"]:
        raise ValueError("VTracer produced no usable paths.")
    return {
        "vectorized": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "image_size": {"width": image_size[0], "height": image_size[1]},
        "colors": metrics["colors"],
        "vectorization_mode": "vtracer",
        "engine": "vtracer",
        "paths": metrics["paths"],
        "layers": metrics["layers"],
        "rectangles": 0,
        "removed_small_regions": 0,
        "settings": {
            "hierarchical": hierarchical,
            "curve_mode": curve_mode,
            "filter_speckle": filter_speckle,
            "color_precision": color_precision,
            "layer_difference": layer_difference,
            "corner_threshold": corner_threshold,
            "length_threshold": length_threshold,
            "max_iterations": max_iterations,
            "splice_threshold": splice_threshold,
            "path_precision": path_precision,
        },
        "warnings": _warnings(int(metrics["paths"]), int(metrics["layers"])),
        "errors": [],
    }


def _run_vtracer(
    input_path: Path,
    destination: Path,
    hierarchical: str,
    curve_mode: str,
    filter_speckle: int,
    color_precision: int,
    layer_difference: int,
    corner_threshold: int,
    length_threshold: float,
    max_iterations: int,
    splice_threshold: int,
    path_precision: int,
) -> None:
    error_path = destination.with_suffix(".vtracer-error.json")
    worker_args = (
        str(input_path),
        str(destination),
        str(error_path),
        hierarchical,
        curve_mode,
        filter_speckle,
        color_precision,
        layer_difference,
        corner_threshold,
        length_threshold,
        max_iterations,
        splice_threshold,
        path_precision,
    )
    if getattr(sys, "frozen", False):
        _vtracer_worker(*worker_args)
        return
    process = multiprocessing.get_context("spawn").Process(
        target=_vtracer_worker,
        args=worker_args,
    )
    process.start()
    process.join()
    if process.exitcode != 0 or not destination.exists():
        detail = f"native process exited with status {process.exitcode}"
        if error_path.exists():
            detail = json.loads(error_path.read_text(encoding="utf-8")).get("error", detail)
        raise RuntimeError(detail)
    error_path.unlink(missing_ok=True)


def _vtracer_worker(
    input_path: str,
    destination: str,
    error_path: str,
    hierarchical: str,
    curve_mode: str,
    filter_speckle: int,
    color_precision: int,
    layer_difference: int,
    corner_threshold: int,
    length_threshold: float,
    max_iterations: int,
    splice_threshold: int,
    path_precision: int,
) -> None:
    try:
        # VTracer 0.6.15's CPython 3.14 wheel crashes when optional values are passed by keyword.
        vtracer.convert_image_to_svg_py(
            input_path,
            destination,
            "color",
            hierarchical,
            curve_mode,
            filter_speckle,
            color_precision,
            layer_difference,
            corner_threshold,
            length_threshold,
            max_iterations,
            splice_threshold,
            path_precision,
        )
    except Exception as error:
        Path(error_path).write_text(json.dumps({"error": str(error)}), encoding="utf-8")
        raise


def _prepare_image(
    input_path: Path,
    destination: Path,
    max_dimension: int,
    remove_background: bool,
    background_tolerance: int,
) -> tuple[int, int]:
    image = Image.open(input_path).convert("RGBA")
    image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    if remove_background:
        background = _corner_background(image)
        pixels = list(image.get_flattened_data())
        cleaned: list[tuple[int, int, int, int]] = []
        for pixel in pixels:
            distance = sum(abs(pixel[channel] - background[channel]) for channel in range(3))
            if distance <= background_tolerance:
                cleaned.append((pixel[0], pixel[1], pixel[2], 0))
            else:
                cleaned.append(pixel)
        image.putdata(cleaned)
    image.save(destination, format="PNG")
    return image.size


def _normalize_vtracer_svg(path: Path, source_name: str) -> dict[str, object]:
    tree = ET.parse(path)
    root = tree.getroot()
    width = _dimension(root.get("width"))
    height = _dimension(root.get("height"))
    if root.get("viewBox") is None and width is not None and height is not None:
        root.set("viewBox", f"0 0 {width:g} {height:g}")

    children = list(root)
    for child in children:
        root.remove(child)

    title = ET.SubElement(root, f"{{{SVG_NS}}}title")
    title.text = f"VTracer embroidery source: {source_name}"

    runs: list[tuple[str, list[ET.Element]]] = []
    for child in children:
        if _local_name(child.tag) == "title":
            continue
        color = _element_color(child)
        if runs and runs[-1][0] == color:
            runs[-1][1].append(child)
        else:
            runs.append((color, [child]))

    colors: list[str] = []
    path_count = 0
    for index, (color, elements) in enumerate(runs, start=1):
        label = f"color {color}" if color != "unknown" else f"artwork {index}"
        layer = ET.SubElement(
            root,
            f"{{{SVG_NS}}}g",
            {
                "id": f"vtracer-layer-{index}",
                f"{{{INKSCAPE_NS}}}groupmode": "layer",
                f"{{{INKSCAPE_NS}}}label": label,
            },
        )
        for element in elements:
            layer.append(element)
            path_count += sum(1 for item in element.iter() if _local_name(item.tag) == "path")
        if color != "unknown" and color not in colors:
            colors.append(color)

    tree.write(path, encoding="utf-8", xml_declaration=True)
    return {"colors": colors, "paths": path_count, "layers": len(runs)}


def _element_color(element: ET.Element) -> str:
    fill = element.get("fill")
    if fill:
        return fill.upper()
    style = element.get("style", "")
    for declaration in style.split(";"):
        name, separator, value = declaration.partition(":")
        if separator and name.strip() == "fill":
            return value.strip().upper()
    child_colors = [_element_color(child) for child in element]
    child_colors = [color for color in child_colors if color != "unknown"]
    return Counter(child_colors).most_common(1)[0][0] if child_colors else "unknown"


def _corner_background(image: Image.Image) -> tuple[int, int, int, int]:
    corners = [
        image.getpixel((0, 0)),
        image.getpixel((image.width - 1, 0)),
        image.getpixel((0, image.height - 1)),
        image.getpixel((image.width - 1, image.height - 1)),
    ]
    return Counter(corners).most_common(1)[0][0]


def _dimension(value: str | None) -> float | None:
    if not value:
        return None
    cleaned = "".join(character for character in value if character.isdigit() or character in ".-")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _warnings(path_count: int, layer_count: int) -> list[str]:
    warnings: list[str] = []
    if path_count > 500:
        warnings.append("VTracer produced many paths; increase filter_speckle or layer_difference before digitizing.")
    if layer_count > 100:
        warnings.append("VTracer produced many color layers; reduce color_precision before digitizing.")
    return warnings
