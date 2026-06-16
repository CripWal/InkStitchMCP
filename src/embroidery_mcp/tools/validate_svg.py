from pathlib import Path
from xml.etree import ElementTree

from embroidery_mcp.models.validation import SvgStats, ValidationResult

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
SHAPE_TAGS = {"circle", "ellipse", "line", "path", "polygon", "polyline", "rect"}
UNSUPPORTED_TAGS = {"foreignObject", "script"}
COLOR_ATTRS = ("fill", "stroke", "color")


def validate_svg_file(path: str) -> ValidationResult:
    svg_path = Path(path).expanduser()
    errors: list[str] = []
    warnings: list[str] = []

    if not svg_path.exists():
        return ValidationResult(valid=False, errors=[f"File not found: {svg_path}"])

    if not svg_path.is_file():
        return ValidationResult(valid=False, errors=[f"Path is not a file: {svg_path}"])

    try:
        tree = ElementTree.parse(svg_path)
    except ElementTree.ParseError as exc:
        return ValidationResult(valid=False, errors=[f"Invalid XML: {exc}"])

    root = tree.getroot()
    if _local_name(root.tag) != "svg":
        errors.append("Root element is not <svg>.")

    elements = list(root.iter())
    paths = 0
    shapes = 0
    colors: set[str] = set()

    for element in elements:
        tag = _local_name(element.tag)
        if tag == "path":
            paths += 1
            _warn_open_path(element, warnings)
        if tag in SHAPE_TAGS:
            shapes += 1
            _warn_tiny_shape(tag, element, warnings)
        if tag in UNSUPPORTED_TAGS:
            warnings.append(f"Unsupported SVG feature: <{tag}>.")
        if tag == "image":
            warnings.append("Embedded bitmap images should be vectorized before stitch assignment.")
        if tag == "text":
            warnings.append("Text should be converted to paths before embroidery export.")

        for attr in COLOR_ATTRS:
            value = element.attrib.get(attr)
            if value and value.lower() not in {"none", "transparent"}:
                colors.add(value.strip())

    stats = SvgStats(
        elements=len(elements),
        paths=paths,
        shapes=shapes,
        colors=len(colors),
    )
    return ValidationResult(
        valid=not errors,
        errors=errors,
        warnings=warnings,
        stats=stats,
    )


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag


def _warn_open_path(element: ElementTree.Element, warnings: list[str]) -> None:
    path_data = element.attrib.get("d", "").strip()
    if path_data and not path_data[-1].lower() == "z":
        warnings.append("Path appears open; open paths may create running stitches or jump risks.")


def _warn_tiny_shape(tag: str, element: ElementTree.Element, warnings: list[str]) -> None:
    dimensions = _shape_dimensions(tag, element)
    if dimensions and min(dimensions) < 1:
        warnings.append(f"Tiny <{tag}> object detected; details under 1px may not stitch cleanly.")


def _shape_dimensions(tag: str, element: ElementTree.Element) -> tuple[float, ...] | None:
    if tag == "rect":
        return _numeric_attrs(element, "width", "height")
    if tag == "circle":
        radius = _float_attr(element, "r")
        return (radius * 2,) if radius is not None else None
    if tag == "ellipse":
        rx = _float_attr(element, "rx")
        ry = _float_attr(element, "ry")
        if rx is not None and ry is not None:
            return (rx * 2, ry * 2)
    if tag == "line":
        x1 = _float_attr(element, "x1") or 0
        y1 = _float_attr(element, "y1") or 0
        x2 = _float_attr(element, "x2") or 0
        y2 = _float_attr(element, "y2") or 0
        return (abs(x2 - x1), abs(y2 - y1))
    return None


def _numeric_attrs(element: ElementTree.Element, *names: str) -> tuple[float, ...] | None:
    values: list[float] = []
    for name in names:
        value = _float_attr(element, name)
        if value is None:
            return None
        values.append(value)
    return tuple(values)


def _float_attr(element: ElementTree.Element, name: str) -> float | None:
    raw_value = element.attrib.get(name)
    if raw_value is None:
        return None
    try:
        return float(raw_value.removesuffix("px"))
    except ValueError:
        return None
