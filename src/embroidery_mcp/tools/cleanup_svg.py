from pathlib import Path
from xml.etree import ElementTree

from embroidery_mcp.tools.validate_svg import validate_svg_file

REMOVABLE_TAGS = {"script", "foreignObject", "metadata", "title", "desc"}
GROUP_TAG = "g"


def cleanup_svg_file(path: str, output_path: str | None = None) -> dict[str, object]:
    input_path = Path(path).expanduser()
    if not input_path.exists():
        return {
            "cleaned": False,
            "input_path": str(input_path),
            "output_path": None,
            "removed_elements": [],
            "warnings": [],
            "errors": [f"File not found: {input_path}"],
        }
    if not input_path.is_file():
        return {
            "cleaned": False,
            "input_path": str(input_path),
            "output_path": None,
            "removed_elements": [],
            "warnings": [],
            "errors": [f"Path is not a file: {input_path}"],
        }

    try:
        tree = ElementTree.parse(input_path)
    except ElementTree.ParseError as exc:
        return {
            "cleaned": False,
            "input_path": str(input_path),
            "output_path": None,
            "removed_elements": [],
            "warnings": [],
            "errors": [f"Invalid XML: {exc}"],
        }

    root = tree.getroot()
    if _local_name(root.tag) != "svg":
        return {
            "cleaned": False,
            "input_path": str(input_path),
            "output_path": None,
            "removed_elements": [],
            "warnings": [],
            "errors": ["Root element is not <svg>."],
        }

    removed_elements: list[str] = []
    _remove_matching_children(root, removed_elements)
    _remove_empty_groups(root, removed_elements)

    destination = _output_path(input_path, output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    ElementTree.indent(tree, space="  ")
    tree.write(destination, encoding="utf-8", xml_declaration=True)

    validation = validate_svg_file(str(destination)).to_dict()
    return {
        "cleaned": validation["valid"],
        "input_path": str(input_path),
        "output_path": str(destination),
        "removed_elements": removed_elements,
        "warnings": validation["warnings"],
        "errors": validation["errors"],
        "validation": validation,
    }


def _output_path(input_path: Path, output_path: str | None) -> Path:
    if output_path:
        return Path(output_path).expanduser()
    return input_path.with_name(f"{input_path.stem}-cleaned{input_path.suffix}")


def _remove_matching_children(parent: ElementTree.Element, removed_elements: list[str]) -> None:
    for child in list(parent):
        tag = _local_name(child.tag)
        if tag in REMOVABLE_TAGS:
            parent.remove(child)
            removed_elements.append(tag)
            continue
        _remove_matching_children(child, removed_elements)


def _remove_empty_groups(parent: ElementTree.Element, removed_elements: list[str]) -> None:
    for child in list(parent):
        _remove_empty_groups(child, removed_elements)
        if _local_name(child.tag) == GROUP_TAG and len(child) == 0 and not child.attrib:
            parent.remove(child)
            removed_elements.append(GROUP_TAG)


def _local_name(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[1]
    return tag
