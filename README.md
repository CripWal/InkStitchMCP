# Embroidery MCP

Local embroidery digitizing with VTracer, Inkscape, Ink/Stitch, and an optional MCP interface.

## Goal

Build an MCP server that helps Codex or Claude inspect and prepare artwork for embroidery workflows. The long-term workflow is:

1. Image cleanup
2. Background removal
3. Color reduction
4. Vectorization
5. SVG cleanup
6. Embroidery analysis
7. Stitch assignment
8. Preview generation
9. Embroidery file export

The project supports three entry points:

- SVG workflow: provide an SVG and the MCP cleans it, analyzes it, generates Ink/Stitch previews, exports DST/PES files, and writes operator reports.
- Image workflow: provide a PNG/JPG and VTracer creates a layered SVG before the SVG operator workflow runs.
- Inkscape extension: select an imported image and run `Extensions > Embroidery MCP > Vectorize Selected Image`. No agent is required.

## Current Scope

Implemented:

- Python project scaffold
- MCP stdio server
- `validate_svg` tool
- `cleanup_svg` tool
- `simulate_design` tool
- `analyze_design` tool
- `check_environment` tool
- `generate_preview` tool
- `generate_stitch_plan` tool
- `export_embroidery` tool
- `create_operator_package` tool
- `vectorize_image` tool
- `create_image_operator_package` tool
- SVG validation tests
- Example SVG and PNG files

Deferred:

- automatic stitch assignment
- advanced photo cleanup and tracing
- thread palette matching

## Requirements

- Python 3.12+
- uv
- Git
- Inkscape
- Ink/Stitch
- Claude Desktop or Codex only when using the optional MCP interface

Verify local tools:

```bash
python --version
uv --version
git --version
/Applications/Inkscape.app/Contents/MacOS/inkscape --version
```

## Setup

```bash
uv sync
```

Run tests:

```bash
uv run pytest
```

Run the MCP smoke test:

```bash
uv run embroidery-mcp-smoke
```

Run the MCP server:

```bash
uv run embroidery-mcp
```

The server uses stdio transport and is intended to be launched by an MCP client.

Register with Codex:

```bash
./scripts/install-codex-mcp.sh
```

List configured Codex MCP servers:

```bash
codex mcp list
```

## Inkscape Extension

Install the development version on macOS:

```bash
./scripts/install-inkscape-extension.sh
```

Restart Inkscape, import or open a PNG/JPG, select the image, then use:

```text
Extensions > Embroidery MCP > Vectorize Selected Image
```

The extension runs VTracer locally and replaces the selected bitmap with editable, ordered color layers. It does not connect to Codex, Claude, or any network service.

Build a self-contained macOS extension archive:

```bash
./scripts/build-macos-inkscape-extension.sh
```

The architecture-specific zip is written to `dist/`. Unpack it and run `install.command`, then restart Inkscape. Public distribution still requires Developer ID signing and Apple notarization; local builds are ad-hoc signed by PyInstaller.

## MCP Tool

### `validate_svg`

Input:

```json
{
  "path": "examples/simple-text.svg"
}
```

Output:

```json
{
  "valid": true,
  "errors": [],
  "warnings": [],
  "stats": {
    "elements": 3,
    "paths": 1,
    "shapes": 2,
    "colors": 3
  }
}
```

The tool checks:

- file existence
- XML parseability
- SVG root element
- element, path, shape, and color counts
- obvious open path warnings
- tiny object warnings
- unsupported SVG feature warnings

### `cleanup_svg`

Input:

```json
{
  "path": "examples/cleanup-source.svg",
  "output_path": "examples/cleanup-source-cleaned.svg"
}
```

Output:

```json
{
  "cleaned": true,
  "input_path": "examples/cleanup-source.svg",
  "output_path": "examples/cleanup-source-cleaned.svg",
  "removed_elements": ["metadata", "title", "desc", "script", "foreignObject", "g"],
  "warnings": [],
  "errors": []
}
```

The tool removes:

- `script`
- `foreignObject`
- `metadata`
- `title`
- `desc`
- empty groups with no attributes

### `simulate_design`

Input:

```json
{
  "path": "examples/simple-text.svg"
}
```

Output:

```json
{
  "ready": false,
  "estimated_stitches": 2050,
  "color_sequence": ["#1f77b4", "#111111", "#d62728"],
  "warnings": ["Path appears open; open paths may create running stitches or jump risks."],
  "recommendations": ["Review open paths; close filled regions or mark intentional running stitches."]
}
```

This is a pure-Python readiness simulation. It does not run Ink/Stitch yet.

### `analyze_design`

Input:

```json
{
  "path": "examples/simple-text.svg"
}
```

Output includes object classification, color sequence, candidate counts, warnings, and operator recommendations. Stitch candidates are recommendations only; v1 does not write Ink/Stitch stitch parameters automatically.

### `check_environment`

Input:

```json
{}
```

Output:

```json
{
  "ready_for_inkstitch": true,
  "inkscape": {
    "available": true,
    "path": "/Applications/Inkscape.app/Contents/MacOS/inkscape",
    "version": "Inkscape 1.4.4 (dcaf3e7, 2026-05-05)"
  },
  "inkstitch": {
    "available": true,
    "app_path": "/Users/chrisgutierrez/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/inkstitch/inkstitch.app",
    "binary_path": "/Users/chrisgutierrez/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/inkstitch/inkstitch.app/Contents/MacOS/inkstitch",
    "match_count": 289
  },
  "recommendations": ["Environment is ready for Ink/Stitch-backed tools."]
}
```

This tool checks the local Mac app path for Inkscape and common user/app extension paths for Ink/Stitch.

### `generate_preview`

Input:

```json
{
  "path": "examples/simple-text.svg",
  "output_path": "examples/simple-text.png"
}
```

Output:

```json
{
  "generated": true,
  "output_path": "examples/simple-text.png",
  "format": "png",
  "bytes": 1252,
  "errors": []
}
```

### `generate_stitch_plan`

Input:

```json
{
  "path": "examples/simple-text.svg",
  "output_path": "examples/simple-text.stitch-plan.svg"
}
```

Output:

```json
{
  "generated": true,
  "output_path": "examples/simple-text.stitch-plan.svg",
  "format": "svg",
  "errors": []
}
```

### `export_embroidery`

Input:

```json
{
  "path": "examples/simple-text.svg",
  "output_path": "examples/simple-text.dst",
  "file_format": "dst"
}
```

Output:

```json
{
  "exported": true,
  "output_path": "examples/simple-text.dst",
  "format": "dst",
  "bytes": 1914,
  "errors": []
}
```

V1 verifies `dst` and `pes`.

### `create_operator_package`

Input:

```json
{
  "path": "examples/simple-text.svg",
  "output_dir": "examples/simple-text-embroidery",
  "formats": ["dst", "pes"]
}
```

Output artifacts:

- cleaned SVG
- PNG preview
- SVG stitch plan
- DST file
- PES file
- `report.json`
- `report.md`

This is the main v1 workflow for operators.

### `vectorize_image`

Input:

```json
{
  "path": "examples/simple-logo.png",
  "output_path": "examples/simple-logo.vectorized.svg",
  "max_dimension": 512,
  "remove_background": true,
  "vectorization_mode": "vtracer",
  "vtracer_hierarchical": "stacked",
  "vtracer_curve_mode": "spline",
  "vtracer_filter_speckle": 8,
  "vtracer_color_precision": 6,
  "vtracer_layer_difference": 16
}
```

Output:

```json
{
  "vectorized": true,
  "output_path": "examples/simple-logo.vectorized.svg",
  "colors": ["#1F77B4", "#D62728"],
  "vectorization_mode": "vtracer",
  "engine": "vtracer",
  "paths": 2,
  "layers": 2,
  "rectangles": 0,
  "errors": []
}
```

V2 defaults to VTracer spline conversion. Consecutive color shapes become Inkscape layers while their original stacking order is preserved. The earlier OpenCV engines remain available as `artwork`, `contours`, and `rectangles` modes.

### `create_image_operator_package`

Input:

```json
{
  "path": "examples/simple-logo.png",
  "output_dir": "examples/simple-logo-embroidery",
  "formats": ["dst", "pes"],
  "max_colors": 10,
  "max_dimension": 360
}
```

This is the image-entry workflow. It writes a vectorized SVG, then produces the same cleaned SVG, previews, DST/PES files, and operator reports as `create_operator_package`.

## Example MCP Config

Use the absolute repo path for reliability:

```json
{
  "mcpServers": {
    "embroidery-mcp": {
      "command": "/Users/chrisgutierrez/.local/bin/uv",
      "args": [
        "--directory",
        "/Users/chrisgutierrez/Projects/InkStitchMCP",
        "run",
        "embroidery-mcp"
      ]
    }
  }
}
```

## Roadmap

Phase 1:

- `validate_svg`
- `cleanup_svg`
- `simulate_design`
- `analyze_design`
- `check_environment`
- `generate_preview`
- `generate_stitch_plan`
- `export_embroidery`
- `create_operator_package`

Future improvements:

- better bitmap tracing for photos
- smarter object merging and simplification
- automatic stitch parameter assignment
- thread palette matching

Phase 2:

- `analyze_design(svg)`
- warnings for tiny objects, excessive density, open paths, overlaps, and jump stitch risks

Phase 3:

- `assign_stitches(svg)`
- fill, satin, and running stitch recommendations

Phase 4:

- `generate_preview(svg)`
- PNG preview, stitch simulation, and color sequence

Phase 5:

- `export_embroidery(svg)`
- PES, DST, EXP, JEF, and VP3 export

## Disclaimer

Embroidery digitizing is both technical and artistic. AI-generated designs should be reviewed and test-stitched before production use.
