from pathlib import Path
from xml.etree import ElementTree

from embroidery_mcp.tools.validate_svg import validate_svg_file

COLOR_ATTRS = ("fill", "stroke", "color")
STITCHABLE_TAGS = {"circle", "ellipse", "line", "path", "polygon", "polyline", "rect"}


def simulate_design_file(path: str) -> dict[str, object]:
    validation = validate_svg_file(path).to_dict()
    if not validation["valid"]:
        return {
            "ready": False,
            "path": path,
            "estimated_stitches": 0,
            "color_sequence": [],
            "warnings": validation["warnings"],
            "errors": validation["errors"],
            "recommendations": ["Fix SVG validation errors before simulation."],
            "validation": validation,
        }

    svg_path = Path(path).expanduser()
    tree = ElementTree.parse(svg_path)
    root = tree.getroot()

    colors = _collect_colors(root)
    stitchable_elements = _count_stitchable_elements(root)
    open_paths = _count_open_paths(root)
    text_elements = _count_tag(root, "text")
    image_elements = _count_tag(root, "image")
    estimated_stitches = _estimate_stitches(stitchable_elements, len(colors), open_paths)

    warnings = list(validation["warnings"])
    recommendations = _recommendations(
        stitchable_elements=stitchable_elements,
        color_count=len(colors),
        open_paths=open_paths,
        text_elements=text_elements,
        image_elements=image_elements,
    )

    return {
        "ready": not warnings and stitchable_elements > 0,
        "path": str(svg_path),
        "estimated_stitches": estimated_stitches,
        "color_sequence": colors,
        "warnings": warnings,
        "errors": [],
        "recommendations": recommendations,
        "stats": {
            "stitchable_elements": stitchable_elements,
            "open_paths": open_paths,
            "text_elements": text_elements,
            "image_elements": image_elements,
            "color_count": len(colors),
        },
        "validation": validation,
    }


def _collect_colors(root: ElementTree.Element) -> list[str]:
    colors: list[str] = []
    seen: set[str] = set()
    for element in root.iter():
        for attr in COLOR_ATTRS:
            value = element.attrib.get(attr)
            if not value:
                continue
            normalized = value.strip()
            if normalized.lower() in {"none", "transparent"}:
                continue
            if normalized not in seen:
                colors.append(normalized)
                seen.add(normalized)
    return colors


def _count_stitchable_elements(root: ElementTree.Element) -> int:
    return sum(1 for element in root.iter() if _local_name(element.tag) in STITCHABLE_TAGS)


def _count_open_paths(root: ElementTree.Element) -> int:
    count = 0
    for element in root.iter():
        if _local_name(element.tag) != "path":
            continue
        path_data = element.attrib.get("d", "").strip()
        if path_data and path_data[-1].lower() != "z":
            count += 1
    return count


def _count_tag(root: ElementTree.Element, tag: str) -> int:
    return sum(1 for element in root.iter() if _local_name(element.tag) == tag)


def _estimate_stitches(stitchable_elements: int, color_count: int, open_paths: int) -> int:
    if stitchable_elements == 0:
        return 0
    return (stitchable_elements * 750) + (color_count * 150) + (open_paths * 100)


def _recommendations(
    stitchable_elements: int,
    color_count: int,
    open_paths: int,
    text_elements: int,
    image_elements: int,
) -> list[str]:
    recommendations: list[str] = []
    if stitchable_elements == 0:
        recommendations.append("Add vector shapes or paths before embroidery processing.")
    if color_count > 8:
        recommendations.append("Reduce colors before stitch assignment.")
    if open_paths:
        recommendations.append("Review open paths; close filled regions or mark intentional running stitches.")
    if text_elements:
        recommendations.append("Convert text to paths before export.")
    if image_elements:
        recommendations.append("Vectorize embedded bitmaps before stitch assignment.")
    if not recommendations:
        recommendations.append("SVG is ready for manual stitch assignment review.")
    return recommendations


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag
