from mcp.server.fastmcp import FastMCP

from embroidery_mcp.tools.analyze_design import analyze_design_file
from embroidery_mcp.tools.cleanup_svg import cleanup_svg_file
from embroidery_mcp.tools.environment import check_environment as check_environment_tool
from embroidery_mcp.tools.inkstitch import (
    export_embroidery_file,
    generate_preview_file,
    generate_stitch_plan_file,
)
from embroidery_mcp.tools.image_pipeline import (
    create_image_operator_package_file,
    vectorize_image_file,
)
from embroidery_mcp.tools.operator_package import create_operator_package_file
from embroidery_mcp.tools.simulate_design import simulate_design_file
from embroidery_mcp.tools.validate_svg import validate_svg_file

mcp = FastMCP("embroidery-mcp")


@mcp.tool()
def validate_svg(path: str) -> dict[str, object]:
    """Validate an SVG for early embroidery-readiness issues."""
    return validate_svg_file(path).to_dict()


@mcp.tool()
def cleanup_svg(path: str, output_path: str | None = None) -> dict[str, object]:
    """Clean unsupported SVG elements and write an embroidery-friendlier SVG."""
    return cleanup_svg_file(path, output_path)


@mcp.tool()
def simulate_design(path: str) -> dict[str, object]:
    """Estimate embroidery readiness from SVG structure without running Ink/Stitch."""
    return simulate_design_file(path)


@mcp.tool()
def analyze_design(path: str) -> dict[str, object]:
    """Classify SVG objects into stitch candidates and operator recommendations."""
    return analyze_design_file(path)


@mcp.tool()
def check_environment() -> dict[str, object]:
    """Report available local embroidery dependencies."""
    return check_environment_tool()


@mcp.tool()
def generate_preview(
    path: str,
    output_path: str | None = None,
    dpi: int = 300,
    line_width: float = 0.3,
) -> dict[str, object]:
    """Generate a PNG embroidery preview using Ink/Stitch."""
    return generate_preview_file(path, output_path, dpi, line_width)


@mcp.tool()
def generate_stitch_plan(path: str, output_path: str | None = None) -> dict[str, object]:
    """Generate an SVG stitch-plan preview using Ink/Stitch."""
    return generate_stitch_plan_file(path, output_path)


@mcp.tool()
def export_embroidery(
    path: str,
    output_path: str | None = None,
    file_format: str = "dst",
) -> dict[str, object]:
    """Export an embroidery machine file using Ink/Stitch."""
    return export_embroidery_file(path, output_path, file_format)


@mcp.tool()
def create_operator_package(
    path: str,
    output_dir: str | None = None,
    formats: list[str] | None = None,
) -> dict[str, object]:
    """Create cleaned SVG, previews, DST/PES files, and operator reports."""
    return create_operator_package_file(path, output_dir, formats)


@mcp.tool()
def vectorize_image(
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
    """Convert a PNG/JPG image into a layered, color-reduced SVG."""
    return vectorize_image_file(
        path,
        output_path,
        max_colors,
        max_dimension,
        remove_background,
        background_tolerance,
        vectorization_mode,
        visual_mode,
        min_region_area,
        path_smoothing,
        merge_close_regions,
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


@mcp.tool()
def create_image_operator_package(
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
    """Vectorize a PNG/JPG image, then create embroidery operator artifacts."""
    return create_image_operator_package_file(
        path,
        output_dir,
        formats,
        max_colors,
        max_dimension,
        remove_background,
        background_tolerance,
        vectorization_mode,
        visual_mode,
        min_region_area,
        path_smoothing,
        merge_close_regions,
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


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
