import shutil
import subprocess
from pathlib import Path

MACOS_INKSCAPE_BINARY = Path("/Applications/Inkscape.app/Contents/MacOS/inkscape")
INKSTITCH_SEARCH_ROOTS = (
    Path.home() / "Library/Application Support/org.inkscape.Inkscape",
    Path("/Applications/Inkscape.app/Contents/Resources/share/inkscape/extensions"),
)


def check_environment() -> dict[str, object]:
    inkscape_path = _find_inkscape()
    inkscape = _inspect_inkscape(inkscape_path)
    inkstitch = _inspect_inkstitch()

    ready = bool(inkscape["available"] and inkstitch["available"])
    recommendations: list[str] = []
    if not inkscape["available"]:
        recommendations.append("Install Inkscape or add the Inkscape binary to PATH.")
    if inkscape["available"] and not inkstitch["available"]:
        recommendations.append("Install Ink/Stitch into Inkscape before preview or embroidery export.")
    if ready:
        recommendations.append("Environment is ready for Ink/Stitch-backed tools.")

    return {
        "ready_for_inkstitch": ready,
        "inkscape": inkscape,
        "inkstitch": inkstitch,
        "recommendations": recommendations,
    }


def _find_inkscape() -> Path | None:
    path_match = shutil.which("inkscape")
    if path_match:
        return Path(path_match)
    if MACOS_INKSCAPE_BINARY.exists():
        return MACOS_INKSCAPE_BINARY
    return None


def _inspect_inkscape(path: Path | None) -> dict[str, object]:
    if path is None:
        return {
            "available": False,
            "path": None,
            "version": None,
            "warnings": [],
            "errors": ["Inkscape binary not found."],
        }

    completed = subprocess.run(
        [str(path), "--version"],
        check=False,
        capture_output=True,
        text=True,
        timeout=15,
    )
    output = "\n".join(part for part in [completed.stdout.strip(), completed.stderr.strip()] if part)
    version = next((line for line in output.splitlines() if line.startswith("Inkscape ")), None)
    warnings = [line for line in output.splitlines() if "WARNING" in line]

    return {
        "available": completed.returncode == 0,
        "path": str(path),
        "version": version,
        "warnings": warnings,
        "errors": [] if completed.returncode == 0 else [output or "Inkscape version check failed."],
    }


def _inspect_inkstitch() -> dict[str, object]:
    matches: list[Path] = []
    for root in INKSTITCH_SEARCH_ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            name = path.name.lower()
            if "inkstitch" in name or "ink-stitch" in name:
                matches.append(path)

    app_path = next((path for path in matches if path.name == "inkstitch.app"), None)
    binary_path = next((path for path in matches if path.name == "inkstitch" and path.is_file()), None)
    extension_dir = next((path for path in matches if path.name == "inkstitch" and path.is_dir()), None)

    return {
        "available": bool(matches),
        "app_path": str(app_path) if app_path else None,
        "binary_path": str(binary_path) if binary_path else None,
        "extension_dir": str(extension_dir) if extension_dir else None,
        "match_count": len(matches),
        "searched": [str(root) for root in INKSTITCH_SEARCH_ROOTS],
    }
