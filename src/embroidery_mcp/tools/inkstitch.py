import os
import subprocess
from pathlib import Path

from embroidery_mcp.tools.environment import check_environment
from embroidery_mcp.tools.validate_svg import validate_svg_file

SUPPORTED_EXPORT_FORMATS = {"dst", "exp", "jef", "pes", "vp3"}


def generate_preview_file(
    path: str,
    output_path: str | None = None,
    dpi: int = 300,
    line_width: float = 0.3,
) -> dict[str, object]:
    input_path = Path(path).expanduser()
    destination = _default_output_path(input_path, output_path, "png")
    validation_error = _validation_error(input_path)
    if validation_error:
        return validation_error

    result = _run_inkstitch(
        [
            "--extension",
            "png_simple",
            f"--line_width={line_width}",
            f"--dpi={dpi}",
            str(input_path),
        ]
    )
    if result["returncode"] != 0:
        return _failure("generate_preview", input_path, destination, result)

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(result["stdout"])
    return {
        "generated": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "format": "png",
        "bytes": destination.stat().st_size,
        "warnings": result["warnings"],
        "errors": [],
    }


def generate_stitch_plan_file(
    path: str,
    output_path: str | None = None,
    layer_visibility: str = "hidden",
    move_to_side: bool = False,
    needle_points: bool = True,
) -> dict[str, object]:
    input_path = Path(path).expanduser()
    destination = _default_output_path(input_path, output_path, "stitch-plan.svg")
    validation_error = _validation_error(input_path)
    if validation_error:
        return validation_error

    result = _run_inkstitch(
        [
            "--extension",
            "stitch_plan_preview",
            f"--layer-visibility={layer_visibility}",
            f"--move-to-side={move_to_side}",
            f"--needle-points={needle_points}",
            str(input_path),
        ]
    )
    if result["returncode"] != 0:
        return _failure("generate_stitch_plan", input_path, destination, result)

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(result["stdout"])
    return {
        "generated": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "format": "svg",
        "bytes": destination.stat().st_size,
        "warnings": result["warnings"],
        "errors": [],
    }


def export_embroidery_file(
    path: str,
    output_path: str | None = None,
    file_format: str = "dst",
) -> dict[str, object]:
    normalized_format = file_format.lower()
    input_path = Path(path).expanduser()
    destination = _default_output_path(input_path, output_path, normalized_format)

    if normalized_format not in SUPPORTED_EXPORT_FORMATS:
        return {
            "exported": False,
            "input_path": str(input_path),
            "output_path": str(destination),
            "format": normalized_format,
            "bytes": 0,
            "warnings": [],
            "errors": [f"Unsupported export format: {file_format}."],
        }

    validation_error = _validation_error(input_path)
    if validation_error:
        validation_error["format"] = normalized_format
        return validation_error

    result = _run_inkstitch(
        [
            "--extension",
            "output",
            f"--format={normalized_format}",
            str(input_path),
        ]
    )
    if result["returncode"] != 0:
        return _failure("export_embroidery", input_path, destination, result, normalized_format)

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(result["stdout"])
    return {
        "exported": True,
        "input_path": str(input_path),
        "output_path": str(destination),
        "format": normalized_format,
        "bytes": destination.stat().st_size,
        "warnings": result["warnings"],
        "errors": [],
    }


def _validation_error(input_path: Path) -> dict[str, object] | None:
    validation = validate_svg_file(str(input_path)).to_dict()
    if validation["valid"]:
        return None
    return {
        "generated": False,
        "exported": False,
        "input_path": str(input_path),
        "output_path": None,
        "bytes": 0,
        "warnings": validation["warnings"],
        "errors": validation["errors"],
        "validation": validation,
    }


def _run_inkstitch(args: list[str]) -> dict[str, object]:
    environment = check_environment()
    binary_path = environment["inkstitch"].get("binary_path")
    inkscape_path = environment["inkscape"].get("path")
    if not binary_path or not inkscape_path:
        return {
            "returncode": 127,
            "stdout": b"",
            "stderr": "Inkscape and Ink/Stitch are required for this tool.",
            "warnings": [],
        }

    env = os.environ.copy()
    env["PATH"] = f"{Path(str(inkscape_path)).parent}:{env.get('PATH', '')}"
    completed = subprocess.run(
        [str(binary_path), *args],
        check=False,
        capture_output=True,
        env=env,
        timeout=60,
    )
    stderr = completed.stderr.decode("utf-8", errors="replace")
    warnings = [line for line in stderr.splitlines() if "WARNING" in line]
    return {
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": stderr,
        "warnings": warnings,
    }


def _default_output_path(input_path: Path, output_path: str | None, extension: str) -> Path:
    if output_path:
        return Path(output_path).expanduser()
    if extension.startswith("."):
        return input_path.with_name(f"{input_path.stem}{extension}")
    if "." in extension:
        return input_path.with_name(f"{input_path.stem}.{extension}")
    return input_path.with_suffix(f".{extension}")


def _failure(
    operation: str,
    input_path: Path,
    output_path: Path,
    result: dict[str, object],
    file_format: str | None = None,
) -> dict[str, object]:
    key = "generated" if operation == "generate_preview" else "exported"
    payload: dict[str, object] = {
        key: False,
        "input_path": str(input_path),
        "output_path": str(output_path),
        "bytes": 0,
        "warnings": result["warnings"],
        "errors": [str(result["stderr"]).strip() or f"{operation} failed."],
    }
    if file_format:
        payload["format"] = file_format
    return payload
