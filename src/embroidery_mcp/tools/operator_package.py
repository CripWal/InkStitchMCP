import json
from pathlib import Path

from embroidery_mcp.tools.analyze_design import analyze_design_file
from embroidery_mcp.tools.cleanup_svg import cleanup_svg_file
from embroidery_mcp.tools.inkstitch import (
    export_embroidery_file,
    generate_preview_file,
    generate_stitch_plan_file,
)

DEFAULT_FORMATS = ("dst", "pes")


def create_operator_package_file(
    path: str,
    output_dir: str | None = None,
    formats: list[str] | None = None,
) -> dict[str, object]:
    input_path = Path(path).expanduser()
    destination = Path(output_dir).expanduser() if output_dir else input_path.with_name(f"{input_path.stem}-embroidery")
    destination.mkdir(parents=True, exist_ok=True)
    requested_formats = [item.lower() for item in (formats or list(DEFAULT_FORMATS))]

    cleaned_path = destination / f"{input_path.stem}.cleaned.svg"
    preview_path = destination / f"{input_path.stem}.preview.png"
    stitch_plan_path = destination / f"{input_path.stem}.stitch-plan.svg"
    report_json_path = destination / "report.json"
    report_md_path = destination / "report.md"

    cleanup = cleanup_svg_file(str(input_path), str(cleaned_path))
    working_svg = cleaned_path if cleanup["cleaned"] else input_path
    analysis = analyze_design_file(str(working_svg))
    preview = generate_preview_file(str(working_svg), str(preview_path))
    stitch_plan = generate_stitch_plan_file(str(working_svg), str(stitch_plan_path))
    exports = {
        file_format: export_embroidery_file(
            str(working_svg),
            str(destination / f"{input_path.stem}.{file_format}"),
            file_format,
        )
        for file_format in requested_formats
    }

    errors = _collect_errors(cleanup, analysis, preview, stitch_plan, *exports.values())
    report = {
        "created": not errors,
        "input_path": str(input_path),
        "output_dir": str(destination),
        "artifacts": {
            "cleaned_svg": str(cleaned_path) if cleaned_path.exists() else None,
            "preview_png": preview.get("output_path") if preview.get("generated") else None,
            "stitch_plan_svg": stitch_plan.get("output_path") if stitch_plan.get("generated") else None,
            "exports": {
                file_format: result.get("output_path") if result.get("exported") else None
                for file_format, result in exports.items()
            },
            "report_json": str(report_json_path),
            "report_md": str(report_md_path),
        },
        "cleanup": cleanup,
        "analysis": analysis,
        "preview": preview,
        "stitch_plan": stitch_plan,
        "exports": exports,
        "warnings": _collect_warnings(cleanup, analysis, preview, stitch_plan, *exports.values()),
        "errors": errors,
    }

    report_json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    report_md_path.write_text(_markdown_report(report), encoding="utf-8")
    report["artifacts"]["report_json"] = str(report_json_path)
    report["artifacts"]["report_md"] = str(report_md_path)
    return report


def _collect_errors(*results: dict[str, object]) -> list[str]:
    errors: list[str] = []
    for result in results:
        errors.extend(str(error) for error in result.get("errors", []))
    return _dedupe(errors)


def _collect_warnings(*results: dict[str, object]) -> list[str]:
    warnings: list[str] = []
    for result in results:
        warnings.extend(str(warning) for warning in result.get("warnings", []))
    return _dedupe(warnings)


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for item in items:
        if item in seen:
            continue
        deduped.append(item)
        seen.add(item)
    return deduped


def _markdown_report(report: dict[str, object]) -> str:
    analysis = report["analysis"]
    summary = analysis.get("summary", {}) if isinstance(analysis, dict) else {}
    counts = summary.get("candidate_counts", {}) if isinstance(summary, dict) else {}
    artifacts = report["artifacts"]
    lines = [
        "# Embroidery Operator Report",
        "",
        f"Input: `{report['input_path']}`",
        f"Output: `{report['output_dir']}`",
        f"Status: {'Ready' if report['created'] else 'Review required'}",
        "",
        "## Stitch Candidates",
        "",
        f"- Running: {counts.get('running_candidate', 0)}",
        f"- Fill: {counts.get('fill_candidate', 0)}",
        f"- Satin: {counts.get('satin_candidate', 0)}",
        f"- Needs conversion: {counts.get('needs_conversion', 0)}",
        f"- Unknown: {counts.get('unknown', 0)}",
        "",
        "## Artifacts",
        "",
    ]
    for name, value in artifacts.items():
        if isinstance(value, dict):
            for file_format, path in value.items():
                lines.append(f"- {file_format.upper()}: `{path}`")
        else:
            lines.append(f"- {name}: `{value}`")
    lines.extend(["", "## Recommendations", ""])
    recommendations = analysis.get("recommendations", []) if isinstance(analysis, dict) else []
    lines.extend(f"- {item}" for item in recommendations)
    if report["warnings"]:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {item}" for item in report["warnings"])
    if report["errors"]:
        lines.extend(["", "## Errors", ""])
        lines.extend(f"- {item}" for item in report["errors"])
    return "\n".join(lines) + "\n"
