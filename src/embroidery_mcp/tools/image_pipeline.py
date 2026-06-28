from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

import cv2
import numpy as np
from PIL import Image

from embroidery_mcp.tools.operator_package import create_operator_package_file
from embroidery_mcp.vtracer_engine import vectorize_with_vtracer

SUPPORTED_IMAGE_FORMATS = {".png", ".jpg", ".jpeg"}
VECTOR_MODES = {"vtracer", "artwork", "contours", "rectangles"}
VISUAL_MODES = {"artwork"}


def vectorize_image_file(
    path: str,
    output_path: str | None = None,
    max_colors: int = 10,
    max_dimension: int = 360,
    remove_background: bool = True,
    background_tolerance: int = 32,
    vectorization_mode: str = "vtracer",
    visual_mode: str = "artwork",
    min_region_area: int = 20,
    path_smoothing: float = 0.4,
    merge_close_regions: bool = True,
    linework_threshold: int = 104,
    linework_saturation_max: int = 96,
    linework_min_area: int = 10,
    fill_min_area: int = 20,
    linework_smoothing: float = 0.25,
    fill_smoothing: float = 0.4,
    vtracer_hierarchical: str = "stacked",
    vtracer_curve_mode: str = "spline",
    vtracer_filter_speckle: int = 8,
    vtracer_color_precision: int = 6,
    vtracer_layer_difference: int = 16,
) -> dict[str, object]:
    input_path = Path(path).expanduser()
    validation_error = _validate_image_input(
        input_path,
        max_colors,
        max_dimension,
        vectorization_mode,
        visual_mode,
        min_region_area,
        path_smoothing,
        linework_threshold,
        linework_saturation_max,
        linework_min_area,
        fill_min_area,
        linework_smoothing,
        fill_smoothing,
        vtracer_hierarchical,
        vtracer_curve_mode,
        vtracer_filter_speckle,
        vtracer_color_precision,
        vtracer_layer_difference,
    )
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

    if vectorization_mode == "vtracer":
        try:
            return vectorize_with_vtracer(
                input_path,
                destination,
                max_dimension,
                remove_background,
                background_tolerance,
                hierarchical=vtracer_hierarchical,
                curve_mode=vtracer_curve_mode,
                filter_speckle=vtracer_filter_speckle,
                color_precision=vtracer_color_precision,
                layer_difference=vtracer_layer_difference,
            )
        except (OSError, RuntimeError, ValueError) as error:
            return _input_error(input_path, f"VTracer failed: {error}")

    if vectorization_mode == "artwork":
        artwork = _vectorize_artwork(
            input_path,
            destination,
            image,
            max_colors,
            background,
            background_tolerance,
            linework_threshold,
            linework_saturation_max,
            linework_min_area,
            fill_min_area,
            linework_smoothing,
            fill_smoothing,
            merge_close_regions,
        )
        if artwork["vectorized"]:
            return artwork

    palette = _foreground_palette(image, max_colors, background, background_tolerance)
    if vectorization_mode == "rectangles":
        return _vectorize_rectangles(input_path, destination, image, palette, background, background_tolerance)

    paths = _contour_paths(image, palette, background, background_tolerance, min_region_area, path_smoothing, merge_close_regions)
    if not paths:
        fallback = _vectorize_rectangles(input_path, destination, image, palette, background, background_tolerance)
        fallback["warnings"] = [*fallback["warnings"], "Contour vectorization produced no usable paths; rectangle fallback was used."]
        return fallback

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(_path_svg(paths, image.size, input_path.name), encoding="utf-8")
    path_count = sum(len(item["paths"]) for item in paths)
    removed_regions = sum(int(item["removed_regions"]) for item in paths)

    return {
        "vectorized": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "image_size": {"width": image.size[0], "height": image.size[1]},
        "colors": [str(item["color"]) for item in paths],
        "vectorization_mode": "contours",
        "paths": path_count,
        "rectangles": 0,
        "removed_small_regions": removed_regions,
        "settings": {
            "min_region_area": min_region_area,
            "path_smoothing": path_smoothing,
            "merge_close_regions": merge_close_regions,
        },
        "warnings": _contour_warnings(path_count, removed_regions),
        "errors": [],
    }


def create_image_operator_package_file(
    path: str,
    output_dir: str | None = None,
    formats: list[str] | None = None,
    max_colors: int = 10,
    max_dimension: int = 360,
    remove_background: bool = True,
    background_tolerance: int = 32,
    vectorization_mode: str = "vtracer",
    visual_mode: str = "artwork",
    min_region_area: int = 20,
    path_smoothing: float = 0.4,
    merge_close_regions: bool = True,
    linework_threshold: int = 104,
    linework_saturation_max: int = 96,
    linework_min_area: int = 10,
    fill_min_area: int = 20,
    linework_smoothing: float = 0.25,
    fill_smoothing: float = 0.4,
    vtracer_hierarchical: str = "stacked",
    vtracer_curve_mode: str = "spline",
    vtracer_filter_speckle: int = 8,
    vtracer_color_precision: int = 6,
    vtracer_layer_difference: int = 16,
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
        vectorization_mode=vectorization_mode,
        visual_mode=visual_mode,
        min_region_area=min_region_area,
        path_smoothing=path_smoothing,
        merge_close_regions=merge_close_regions,
        linework_threshold=linework_threshold,
        linework_saturation_max=linework_saturation_max,
        linework_min_area=linework_min_area,
        fill_min_area=fill_min_area,
        linework_smoothing=linework_smoothing,
        fill_smoothing=fill_smoothing,
        vtracer_hierarchical=vtracer_hierarchical,
        vtracer_curve_mode=vtracer_curve_mode,
        vtracer_filter_speckle=vtracer_filter_speckle,
        vtracer_color_precision=vtracer_color_precision,
        vtracer_layer_difference=vtracer_layer_difference,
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


def _validate_image_input(
    input_path: Path,
    max_colors: int,
    max_dimension: int,
    vectorization_mode: str,
    visual_mode: str,
    min_region_area: int,
    path_smoothing: float,
    linework_threshold: int,
    linework_saturation_max: int,
    linework_min_area: int,
    fill_min_area: int,
    linework_smoothing: float,
    fill_smoothing: float,
    vtracer_hierarchical: str,
    vtracer_curve_mode: str,
    vtracer_filter_speckle: int,
    vtracer_color_precision: int,
    vtracer_layer_difference: int,
) -> dict[str, object] | None:
    if not input_path.exists():
        return _input_error(input_path, f"File not found: {input_path}")
    if not input_path.is_file():
        return _input_error(input_path, f"Path is not a file: {input_path}")
    if input_path.suffix.lower() not in SUPPORTED_IMAGE_FORMATS:
        return _input_error(input_path, f"Unsupported image format: {input_path.suffix}")
    if not 2 <= max_colors <= 16:
        return _input_error(input_path, "max_colors must be between 2 and 16.")
    if not 32 <= max_dimension <= 2048:
        return _input_error(input_path, "max_dimension must be between 32 and 2048.")
    if vectorization_mode not in VECTOR_MODES:
        return _input_error(input_path, "vectorization_mode must be one of: vtracer, artwork, contours, rectangles.")
    if visual_mode not in VISUAL_MODES:
        return _input_error(input_path, "visual_mode must be artwork.")
    if min_region_area < 0:
        return _input_error(input_path, "min_region_area must be zero or greater.")
    if not 0 <= path_smoothing <= 10:
        return _input_error(input_path, "path_smoothing must be between 0 and 10.")
    if not 0 <= linework_threshold <= 255:
        return _input_error(input_path, "linework_threshold must be between 0 and 255.")
    if not 0 <= linework_saturation_max <= 255:
        return _input_error(input_path, "linework_saturation_max must be between 0 and 255.")
    if linework_min_area < 0:
        return _input_error(input_path, "linework_min_area must be zero or greater.")
    if fill_min_area < 0:
        return _input_error(input_path, "fill_min_area must be zero or greater.")
    if not 0 <= linework_smoothing <= 10:
        return _input_error(input_path, "linework_smoothing must be between 0 and 10.")
    if not 0 <= fill_smoothing <= 10:
        return _input_error(input_path, "fill_smoothing must be between 0 and 10.")
    if vtracer_hierarchical not in {"stacked", "cutout"}:
        return _input_error(input_path, "vtracer_hierarchical must be stacked or cutout.")
    if vtracer_curve_mode not in {"spline", "polygon", "none"}:
        return _input_error(input_path, "vtracer_curve_mode must be spline, polygon, or none.")
    if not 0 <= vtracer_filter_speckle <= 128:
        return _input_error(input_path, "vtracer_filter_speckle must be between 0 and 128.")
    if not 1 <= vtracer_color_precision <= 8:
        return _input_error(input_path, "vtracer_color_precision must be between 1 and 8.")
    if not 0 <= vtracer_layer_difference <= 255:
        return _input_error(input_path, "vtracer_layer_difference must be between 0 and 255.")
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
    excluded_mask: np.ndarray | None = None,
) -> list[tuple[int, int, int]]:
    buckets: Counter[tuple[int, int, int]] = Counter()
    for y in range(image.height):
        for x in range(image.width):
            if excluded_mask is not None and excluded_mask[y, x]:
                continue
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


def _vectorize_rectangles(
    input_path: Path,
    destination: Path,
    image: Image.Image,
    palette: list[tuple[int, int, int]],
    background: tuple[int, int, int, int] | None,
    background_tolerance: int,
) -> dict[str, object]:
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
        "vectorization_mode": "rectangles",
        "paths": 0,
        "rectangles": len(rects),
        "removed_small_regions": 0,
        "warnings": _vector_warnings(len(rects)),
        "errors": [],
    }


def _vectorize_artwork(
    input_path: Path,
    destination: Path,
    image: Image.Image,
    max_colors: int,
    background: tuple[int, int, int, int] | None,
    background_tolerance: int,
    linework_threshold: int,
    linework_saturation_max: int,
    linework_min_area: int,
    fill_min_area: int,
    linework_smoothing: float,
    fill_smoothing: float,
    merge_close_regions: bool,
) -> dict[str, object]:
    foreground = _foreground_mask(image, background, background_tolerance)
    linework_mask = _linework_mask(image, foreground, linework_threshold, linework_saturation_max)
    if merge_close_regions:
        linework_mask = _clean_mask(linework_mask, close_iterations=1, open_iterations=0)

    palette = _foreground_palette(image, max_colors, background, background_tolerance, excluded_mask=linework_mask)
    if not palette:
        return _input_error(input_path, "No fill colors found after linework extraction.")

    fill_groups = _contour_paths(
        image,
        palette,
        background,
        background_tolerance,
        fill_min_area,
        fill_smoothing,
        merge_close_regions,
        excluded_mask=linework_mask,
    )
    linework_color = _dominant_mask_color(image, linework_mask) or (64, 64, 64)
    linework_group = _mask_path_group(
        linework_mask,
        _hex(linework_color),
        "linework",
        linework_min_area,
        linework_smoothing,
    )
    groups = [*fill_groups]
    linework_paths = 0
    linework_removed = 0
    if linework_group:
        groups.append(linework_group)
        linework_paths = len(linework_group["paths"])
        linework_removed = int(linework_group["removed_regions"])
    if not groups:
        return _input_error(input_path, "Artwork vectorization produced no usable paths.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(_path_svg(groups, image.size, input_path.name), encoding="utf-8")
    fill_paths = sum(len(item["paths"]) for item in fill_groups)
    fill_removed = sum(int(item["removed_regions"]) for item in fill_groups)
    total_paths = fill_paths + linework_paths
    removed_regions = fill_removed + linework_removed

    return {
        "vectorized": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "image_size": {"width": image.size[0], "height": image.size[1]},
        "colors": [str(item["color"]) for item in groups],
        "vectorization_mode": "artwork",
        "visual_mode": "artwork",
        "paths": total_paths,
        "fill_paths": fill_paths,
        "linework_paths": linework_paths,
        "rectangles": 0,
        "removed_small_regions": removed_regions,
        "settings": {
            "linework_threshold": linework_threshold,
            "linework_saturation_max": linework_saturation_max,
            "linework_min_area": linework_min_area,
            "fill_min_area": fill_min_area,
            "linework_smoothing": linework_smoothing,
            "fill_smoothing": fill_smoothing,
            "merge_close_regions": merge_close_regions,
        },
        "warnings": _artwork_warnings(total_paths, removed_regions, linework_paths),
        "errors": [],
    }


def _contour_paths(
    image: Image.Image,
    palette: list[tuple[int, int, int]],
    background: tuple[int, int, int, int] | None,
    background_tolerance: int,
    min_region_area: int,
    path_smoothing: float,
    merge_close_regions: bool,
    excluded_mask: np.ndarray | None = None,
) -> list[dict[str, object]]:
    assignments = _palette_assignments(image, palette, background, background_tolerance, excluded_mask)
    kernel = np.ones((3, 3), np.uint8)
    groups: list[dict[str, object]] = []
    for index, color in enumerate(palette):
        mask = np.where(assignments == index, 255, 0).astype(np.uint8)
        if merge_close_regions:
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        contours, _hierarchy = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        paths: list[dict[str, object]] = []
        removed_regions = 0
        total_area = 0.0
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_region_area:
                removed_regions += 1
                continue
            perimeter = cv2.arcLength(contour, True)
            epsilon = perimeter * (path_smoothing / 100)
            simplified = cv2.approxPolyDP(contour, epsilon, True)
            path = _contour_path(simplified)
            if path:
                paths.append({"d": path, "area": area})
                total_area += area
        if paths:
            groups.append(
                {
                    "color": _hex(color),
                    "label": f"fill {_hex(color)}",
                    "paths": sorted(paths, key=lambda item: float(item["area"]), reverse=True),
                    "removed_regions": removed_regions,
                    "total_area": total_area,
                }
            )
    return sorted(groups, key=lambda item: float(item["total_area"]), reverse=True)


def _mask_path_group(
    mask: np.ndarray,
    color: str,
    label: str,
    min_region_area: int,
    path_smoothing: float,
) -> dict[str, object] | None:
    contours, _hierarchy = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    paths: list[dict[str, object]] = []
    removed_regions = 0
    total_area = 0.0
    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_region_area:
            removed_regions += 1
            continue
        perimeter = cv2.arcLength(contour, True)
        epsilon = perimeter * (path_smoothing / 100)
        simplified = cv2.approxPolyDP(contour, epsilon, True)
        path = _contour_path(simplified)
        if path:
            paths.append({"d": path, "area": area})
            total_area += area
    if not paths:
        return None
    return {
        "color": color,
        "label": label,
        "paths": sorted(paths, key=lambda item: float(item["area"]), reverse=True),
        "removed_regions": removed_regions,
        "total_area": total_area,
    }


def _foreground_mask(
    image: Image.Image,
    background: tuple[int, int, int, int] | None,
    tolerance: int,
) -> np.ndarray:
    mask = np.zeros((image.height, image.width), dtype=bool)
    pixels = np.array(image)
    for y in range(image.height):
        for x in range(image.width):
            pixel = tuple(int(value) for value in pixels[y, x])
            mask[y, x] = pixel[3] > 0 and not _is_background(pixel, background, tolerance)
    return mask


def _linework_mask(image: Image.Image, foreground: np.ndarray, threshold: int, saturation_max: int) -> np.ndarray:
    pixels = np.array(image)
    rgb = pixels[:, :, :3].astype(np.float32)
    luminance = (0.299 * rgb[:, :, 0]) + (0.587 * rgb[:, :, 1]) + (0.114 * rgb[:, :, 2])
    saturation = rgb.max(axis=2) - rgb.min(axis=2)
    dark = luminance <= threshold
    muted = saturation <= saturation_max
    return np.logical_and(foreground, np.logical_and(dark, muted))


def _clean_mask(mask: np.ndarray, close_iterations: int = 1, open_iterations: int = 1) -> np.ndarray:
    kernel = np.ones((3, 3), np.uint8)
    cleaned = np.where(mask, 255, 0).astype(np.uint8)
    if close_iterations:
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel, iterations=close_iterations)
    if open_iterations:
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel, iterations=open_iterations)
    return cleaned > 0


def _dominant_mask_color(image: Image.Image, mask: np.ndarray) -> tuple[int, int, int] | None:
    buckets: Counter[tuple[int, int, int]] = Counter()
    pixels = np.array(image)
    for y in range(image.height):
        for x in range(image.width):
            if mask[y, x]:
                buckets[_bucket(tuple(int(value) for value in pixels[y, x]))] += 1
    if not buckets:
        return None
    return buckets.most_common(1)[0][0]


def _palette_assignments(
    image: Image.Image,
    palette: list[tuple[int, int, int]],
    background: tuple[int, int, int, int] | None,
    tolerance: int,
    excluded_mask: np.ndarray | None = None,
) -> np.ndarray:
    assignments = np.full((image.height, image.width), -1, dtype=np.int16)
    pixels = np.array(image)
    nearest: dict[tuple[int, int, int, int], int] = {}
    for y in range(image.height):
        for x in range(image.width):
            if excluded_mask is not None and excluded_mask[y, x]:
                continue
            pixel = tuple(int(value) for value in pixels[y, x])
            if pixel[3] == 0 or _is_background(pixel, background, tolerance):
                continue
            if pixel not in nearest:
                nearest[pixel] = palette.index(_nearest_color(pixel, palette))
            assignments[y, x] = nearest[pixel]
    return assignments


def _contour_path(contour: np.ndarray) -> str | None:
    points = contour.reshape(-1, 2).astype(float)
    if len(points) < 3:
        return None
    if len(points) == 3:
        commands = [f"M {_format_number(points[0][0])} {_format_number(points[0][1])}"]
        commands.extend(f"L {_format_number(point[0])} {_format_number(point[1])}" for point in points[1:])
        commands.append("Z")
        return " ".join(commands)

    commands = [f"M {_format_number(points[0][0])} {_format_number(points[0][1])}"]
    for index in range(len(points)):
        p0 = points[index - 1]
        p1 = points[index]
        p2 = points[(index + 1) % len(points)]
        p3 = points[(index + 2) % len(points)]
        c1 = p1 + (p2 - p0) / 6
        c2 = p2 - (p3 - p1) / 6
        commands.append(
            "C "
            f"{_format_number(c1[0])} {_format_number(c1[1])} "
            f"{_format_number(c2[0])} {_format_number(c2[1])} "
            f"{_format_number(p2[0])} {_format_number(p2[1])}"
        )
    commands.append("Z")
    return " ".join(commands)


def _format_number(value: float | int) -> str:
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:.2f}".rstrip("0").rstrip(".")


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


def _path_svg(paths: list[dict[str, object]], size: tuple[int, int], source_name: str) -> str:
    width, height = size
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}">',
        f'  <title>Vectorized embroidery source: {escape(source_name)}</title>',
    ]
    for index, group in enumerate(paths):
        color = str(group["color"])
        label = escape(str(group.get("label", color)))
        lines.append(f'  <g id="color-{index}" inkscape:groupmode="layer" inkscape:label="{label}">')
        for path in group["paths"]:
            lines.append(f'    <path d="{path["d"]}" fill="{color}" stroke="none"/>')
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


def _contour_warnings(path_count: int, removed_regions: int) -> list[str]:
    warnings: list[str] = []
    if path_count > 250:
        warnings.append("Vectorized image contains many paths. Use fewer colors, more smoothing, or a smaller max_dimension for easier digitizing.")
    if removed_regions:
        warnings.append(f"Removed {removed_regions} tiny regions below the minimum stitchable area.")
    return warnings


def _artwork_warnings(path_count: int, removed_regions: int, linework_paths: int) -> list[str]:
    warnings = _contour_warnings(path_count, removed_regions)
    if not linework_paths:
        warnings.append("No linework layer was detected; try increasing linework_threshold for outlined artwork.")
    return warnings
