from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

from embroidery_mcp.tools.operator_package import create_operator_package_file

SUPPORTED_IMAGE_FORMATS = {".png", ".jpg", ".jpeg"}


def vectorize_image_file(
    path: str,
    output_path: str | None = None,
    max_colors: int = 6,
    max_dimension: int = 160,
    remove_background: bool = True,
    background_tolerance: int = 32,
) -> dict[str, object]:
    input_path = Path(path).expanduser()
    validation_error = _validate_image_input(input_path, max_colors, max_dimension)
    if validation_error:
        return validation_error

    destination = Path(output_path).expanduser() if output_path else input_path.with_suffix(".vectorized.svg")
    image = Image.open(input_path).convert("RGBA")
    image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    background = _corner_background(image) if remove_background else None
    if not _has_visible_foreground(image, background, background_tolerance):
        return {
            "vectorized": False,
            "input_path": str(input_path),
            "output_path": str(destination),
            "warnings": [],
            "errors": ["No visible foreground pixels found after background removal."],
        }

    palette = _foreground_palette(image, max_colors, background, background_tolerance)
    color_map = _color_map(image, palette, background, background_tolerance)
    rects = _merged_rects(color_map, image.size)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(_svg(rects, image.size, input_path.name), encoding="utf-8")

    return {
        "vectorized": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "image_size": {"width": image.size[0], "height": image.size[1]},
        "colors": sorted({rect["color"] for rect in rects}),
        "rectangles": len(rects),
        "warnings": _vector_warnings(len(rects)),
        "errors": [],
    }


def create_image_operator_package_file(
    path: str,
    output_dir: str | None = None,
    formats: list[str] | None = None,
    max_colors: int = 6,
    max_dimension: int = 160,
    remove_background: bool = True,
    background_tolerance: int = 32,
) -> dict[str, object]:
    input_path = Path(path).expanduser()
    destination = Path(output_dir).expanduser() if output_dir else input_path.with_name(f"{input_path.stem}-embroidery")
    destination.mkdir(parents=True, exist_ok=True)
    vectorized_path = destination / f"{input_path.stem}.vectorized.svg"
    vectorized = vectorize_image_file(
        str(input_path),
        str(vectorized_path),
        max_colors=max_colors,
        max_dimension=max_dimension,
        remove_background=remove_background,
        background_tolerance=background_tolerance,
    )
    if not vectorized["vectorized"]:
        return {
            "created": False,
            "input_path": str(input_path),
            "output_dir": str(destination),
            "vectorized": vectorized,
            "errors": vectorized["errors"],
            "warnings": vectorized["warnings"],
        }

    package = create_operator_package_file(str(vectorized_path), str(destination), formats)
    package["source_image"] = str(input_path)
    package["vectorized"] = vectorized
    return package


def _validate_image_input(input_path: Path, max_colors: int, max_dimension: int) -> dict[str, object] | None:
    if not input_path.exists():
        return _input_error(input_path, f"File not found: {input_path}")
    if not input_path.is_file():
        return _input_error(input_path, f"Path is not a file: {input_path}")
    if input_path.suffix.lower() not in SUPPORTED_IMAGE_FORMATS:
        return _input_error(input_path, f"Unsupported image format: {input_path.suffix}")
    if not 2 <= max_colors <= 16:
        return _input_error(input_path, "max_colors must be between 2 and 16.")
    if not 32 <= max_dimension <= 512:
        return _input_error(input_path, "max_dimension must be between 32 and 512.")
    return None


def _input_error(input_path: Path, message: str) -> dict[str, object]:
    return {
        "vectorized": False,
        "input_path": str(input_path),
        "output_path": None,
        "warnings": [],
        "errors": [message],
    }


def _has_visible_foreground(
    image: Image.Image,
    background: tuple[int, int, int, int] | None,
    tolerance: int,
) -> bool:
    for y in range(image.height):
        for x in range(image.width):
            pixel = image.getpixel((x, y))
            if pixel[3] > 0 and not _is_background(pixel, background, tolerance):
                return True
    return False


def _foreground_palette(
    image: Image.Image,
    max_colors: int,
    background: tuple[int, int, int, int] | None,
    tolerance: int,
) -> list[tuple[int, int, int]]:
    buckets: Counter[tuple[int, int, int]] = Counter()
    for y in range(image.height):
        for x in range(image.width):
            pixel = image.getpixel((x, y))
            if pixel[3] == 0 or _is_background(pixel, background, tolerance):
                continue
            buckets[_bucket(pixel)] += 1
    return [color for color, _count in buckets.most_common(max_colors)]


def _color_map(
    original: Image.Image,
    palette: list[tuple[int, int, int]],
    background: tuple[int, int, int, int] | None,
    tolerance: int,
) -> dict[tuple[int, int], str]:
    colors: dict[tuple[int, int], str] = {}
    for y in range(original.height):
        for x in range(original.width):
            original_pixel = original.getpixel((x, y))
            if original_pixel[3] == 0 or _is_background(original_pixel, background, tolerance):
                continue
            colors[(x, y)] = _hex(_nearest_color(original_pixel, palette))
    return colors


def _merged_rects(color_map: dict[tuple[int, int], str], size: tuple[int, int]) -> list[dict[str, object]]:
    active: dict[tuple[str, int, int], dict[str, object]] = {}
    finished: list[dict[str, object]] = []
    width, height = size
    for y in range(height):
        row_keys: set[tuple[str, int, int]] = set()
        for color, x_start, run_width in _row_runs(color_map, y, width):
            key = (color, x_start, run_width)
            row_keys.add(key)
            if key in active:
                active[key]["height"] = int(active[key]["height"]) + 1
            else:
                active[key] = {"color": color, "x": x_start, "y": y, "width": run_width, "height": 1}
        for key in list(active):
            if key not in row_keys:
                finished.append(active.pop(key))
    finished.extend(active.values())
    return finished


def _row_runs(
    color_map: dict[tuple[int, int], str],
    y: int,
    width: int,
) -> list[tuple[str, int, int]]:
    runs: list[tuple[str, int, int]] = []
    x = 0
    while x < width:
        color = color_map.get((x, y))
        if color is None:
            x += 1
            continue
        start = x
        while x < width and color_map.get((x, y)) == color:
            x += 1
        runs.append((color, start, x - start))
    return runs


def _svg(rects: list[dict[str, object]], size: tuple[int, int], source_name: str) -> str:
    width, height = size
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for rect in rects:
        grouped[str(rect["color"])].append(rect)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}">',
        f'  <title>Vectorized embroidery source: {escape(source_name)}</title>',
    ]
    for index, color in enumerate(sorted(grouped)):
        lines.append(f'  <g id="color-{index}" inkscape:groupmode="layer" inkscape:label="{color}">')
        for rect in grouped[color]:
            lines.append(
                f'    <rect x="{rect["x"]}" y="{rect["y"]}" width="{rect["width"]}" height="{rect["height"]}" fill="{color}" stroke="none"/>'
            )
        lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _corner_background(image: Image.Image) -> tuple[int, int, int, int]:
    points = [
        image.getpixel((0, 0)),
        image.getpixel((image.width - 1, 0)),
        image.getpixel((0, image.height - 1)),
        image.getpixel((image.width - 1, image.height - 1)),
    ]
    return Counter(points).most_common(1)[0][0]


def _is_background(
    pixel: tuple[int, int, int, int],
    background: tuple[int, int, int, int] | None,
    tolerance: int,
) -> bool:
    if background is None:
        return False
    return sum(abs(pixel[index] - background[index]) for index in range(3)) <= tolerance


def _bucket(pixel: tuple[int, int, int, int]) -> tuple[int, int, int]:
    bucket_size = 24
    return tuple(min(255, round(pixel[index] / bucket_size) * bucket_size) for index in range(3))


def _nearest_color(
    pixel: tuple[int, int, int, int],
    palette: list[tuple[int, int, int]],
) -> tuple[int, int, int]:
    if not palette:
        return pixel[:3]
    return min(
        palette,
        key=lambda color: sum((pixel[index] - color[index]) ** 2 for index in range(3)),
    )


def _hex(pixel: tuple[int, int, int] | tuple[int, int, int, int]) -> str:
    return f"#{pixel[0]:02x}{pixel[1]:02x}{pixel[2]:02x}"


def _vector_warnings(rect_count: int) -> list[str]:
    if rect_count > 2500:
        return ["Vectorized image has many small regions; simplify artwork or reduce max_dimension before production stitching."]
    return []
