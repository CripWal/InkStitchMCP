from __future__ import annotations

import argparse
import json
import multiprocessing
from pathlib import Path

from embroidery_mcp.vtracer_engine import vectorize_with_vtracer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local backend for the Embroidery MCP Inkscape extension.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-dimension", type=int, default=512)
    parser.add_argument("--background-tolerance", type=int, default=32)
    parser.add_argument("--filter-speckle", type=int, default=8)
    parser.add_argument("--color-precision", type=int, default=6)
    parser.add_argument("--layer-difference", type=int, default=16)
    parser.add_argument("--hierarchical", choices=("stacked", "cutout"), default="stacked")
    parser.add_argument("--curve-mode", choices=("spline", "polygon", "none"), default="spline")
    parser.add_argument("--keep-background", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    options = build_parser().parse_args(argv)
    input_path = Path(options.input).expanduser()
    output_path = Path(options.output).expanduser()
    if not input_path.is_file() or input_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
        result = {"vectorized": False, "errors": [f"Unsupported or missing image: {input_path}"], "warnings": []}
    else:
        try:
            result = vectorize_with_vtracer(
                input_path,
                output_path,
                options.max_dimension,
                not options.keep_background,
                options.background_tolerance,
                hierarchical=options.hierarchical,
                curve_mode=options.curve_mode,
                filter_speckle=options.filter_speckle,
                color_precision=options.color_precision,
                layer_difference=options.layer_difference,
            )
        except (OSError, RuntimeError, ValueError) as error:
            result = {"vectorized": False, "errors": [f"VTracer failed: {error}"], "warnings": []}
    print(json.dumps(result))
    return 0 if result.get("vectorized") and output_path.exists() else 1


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
