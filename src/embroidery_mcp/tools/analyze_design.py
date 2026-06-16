from pathlib import Path
from xml.etree import ElementTree

from embroidery_mcp.tools.validate_svg import validate_svg_file

SHAPE_TAGS = {"circle", "ellipse", "line", "path", "polygon", "polyline", "rect"}


def analyze_design_file(path: str) -> dict[str, object]:
    validation = validate_svg_file(path).to_dict()
    if not validation["valid"]:
        return {
            "analyzed": False,
            "path": path,
            "errors": validation["errors"],
            "warnings": validation["warnings"],
            "validation": validation,
        }

    svg_path = Path(path).expanduser()
    root = ElementTree.parse(svg_path).getroot()
    objects: list[dict[str, object]] = []
    color_sequence: list[str] = []
    seen_colors: set[str] = set()

    for index, element in enumerate(root.iter()):
        tag = _local_name(element.tag)
        if tag not in SHAPE_TAGS and tag not in {"image", "text"}:
            continue
        style = _style_attrs(element)
        fill = _attr(element, style, "fill")
        stroke = _attr(element, style, "stroke")
        stroke_width = _float_value(_attr(element, style, "stroke-width"))
        for color in _colors(fill, stroke):
            if color not in seen_colors:
                color_sequence.append(color)
                seen_colors.add(color)
        objects.append(
            {
                "index": index,
                "id": element.attrib.get("id"),
                "tag": tag,
                "stitch_candidate": _classify_candidate(tag, element, fill, stroke, stroke_width),
                "fill": fill,
                "stroke": stroke,
                "stroke_width": stroke_width,
                "warnings": _object_warnings(tag, element, fill, stroke),
            }
        )

    counts = _candidate_counts(objects)
    warnings = list(validation["warnings"])
    warnings.extend(warning for item in objects for warning in item["warnings"])
    recommendations = _recommendations(counts, objects)

    return {
        "analyzed": True,
        "path": str(svg_path),
        "summary": {
            "object_count": len(objects),
            "color_count": len(color_sequence),
            "color_sequence": color_sequence,
            "candidate_counts": counts,
        },
        "objects": objects,
        "warnings": warnings,
        "errors": [],
        "recommendations": recommendations,
        "validation": validation,
    }


def _classify_candidate(
    tag: str,
    element: ElementTree.Element,
    fill: str | None,
    stroke: str | None,
    stroke_width: float | None,
) -> str:
    has_fill = bool(fill and fill.lower() not in {"none", "transparent"})
    has_stroke = bool(stroke and stroke.lower() not in {"none", "transparent"})
    if tag in {"image", "text"}:
        return "needs_conversion"
    if has_stroke and stroke_width and stroke_width >= 2:
        return "satin_candidate"
    if has_fill and tag in {"circle", "ellipse", "polygon", "rect"}:
        return "fill_candidate"
    if tag == "path" and has_fill and _closed_path(element):
        return "fill_candidate"
    if tag in {"line", "polyline"} or (tag == "path" and has_stroke):
        return "running_candidate"
    if has_fill:
        return "fill_candidate"
    return "unknown"


def _object_warnings(
    tag: str,
    element: ElementTree.Element,
    fill: str | None,
    stroke: str | None,
) -> list[str]:
    warnings: list[str] = []
    if tag == "text":
        warnings.append("Text object should be converted to paths before export.")
    if tag == "image":
        warnings.append("Embedded image should be vectorized before export.")
    if tag == "path" and element.attrib.get("d", "").strip() and not _closed_path(element):
        warnings.append("Open path may create running stitches or jumps.")
    if not fill and not stroke and tag in SHAPE_TAGS:
        warnings.append("Shape has no fill or stroke.")
    return warnings


def _recommendations(counts: dict[str, int], objects: list[dict[str, object]]) -> list[str]:
    recommendations: list[str] = []
    if counts.get("needs_conversion", 0):
        recommendations.append("Convert text and embedded images to vector paths before production export.")
    if counts.get("unknown", 0):
        recommendations.append("Review unclassified shapes manually before stitching.")
    if counts.get("satin_candidate", 0):
        recommendations.append("Review wide strokes as satin candidates in Ink/Stitch params.")
    if counts.get("fill_candidate", 0):
        recommendations.append("Review filled regions for density, underlay, and stitch angle.")
    if counts.get("running_candidate", 0):
        recommendations.append("Review open paths as running stitch candidates or close filled shapes.")
    if not objects:
        recommendations.append("No stitchable SVG objects found.")
    return recommendations


def _candidate_counts(objects: list[dict[str, object]]) -> dict[str, int]:
    counts = {
        "running_candidate": 0,
        "fill_candidate": 0,
        "satin_candidate": 0,
        "needs_conversion": 0,
        "unknown": 0,
    }
    for item in objects:
        candidate = str(item["stitch_candidate"])
        counts[candidate] = counts.get(candidate, 0) + 1
    return counts


def _style_attrs(element: ElementTree.Element) -> dict[str, str]:
    attrs: dict[str, str] = {}
    style = element.attrib.get("style", "")
    for part in style.split(";"):
        if ":" not in part:
            continue
        key, value = part.split(":", 1)
        attrs[key.strip()] = value.strip()
    return attrs


def _attr(element: ElementTree.Element, style: dict[str, str], name: str) -> str | None:
    return element.attrib.get(name) or style.get(name)


def _colors(*values: str | None) -> list[str]:
    colors: list[str] = []
    for value in values:
        if value and value.lower() not in {"none", "transparent"}:
            colors.append(value)
    return colors


def _closed_path(element: ElementTree.Element) -> bool:
    path_data = element.attrib.get("d", "").strip()
    return bool(path_data and path_data[-1].lower() == "z")


def _float_value(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value.removesuffix("px"))
    except ValueError:
        return None


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag
