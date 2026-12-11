# Embroidery MCP

Embroidery MCP is a local Model Context Protocol server for AI-assisted embroidery digitizing workflows. It helps MCP clients inspect SVG or bitmap artwork, prepare simple embroidery-ready packages, and call Inkscape/Ink/Stitch for preview and machine-file output.

## What It Does

The long-term workflow is:

1. Image cleanup
2. Background removal
3. Color reduction
4. Vectorization
5. SVG cleanup
6. Embroidery analysis
7. Stitch assignment
8. Preview generation
9. Embroidery file export

Version 1 supports two workflows:

- SVG workflow: provide an SVG and the MCP cleans it, analyzes it, generates Ink/Stitch previews, exports DST/PES files, and writes operator reports.
- Image workflow: provide a PNG/JPG and the MCP reduces colors, removes a simple corner-sampled background, creates a layered SVG by color, then runs the SVG operator workflow.

## Features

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

Not yet implemented:

- automatic stitch assignment
- advanced photo cleanup and tracing
- thread palette matching

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Git
- Inkscape
- Ink/Stitch
- An MCP client that supports stdio servers, such as Codex or Claude Desktop

Verify local tools:

```bash
python --version
uv --version
git --version
inkscape --version
```

On macOS, the Inkscape binary may also be available at:

```bash
/Applications/Inkscape.app/Contents/MacOS/inkscape --version
```

## Setup

Clone the repo and install dependencies:

```bash
git clone https://github.com/CripWal/InkStitchMCP.git
cd InkStitchMCP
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

Register with Codex from the repo root:

```bash
./scripts/install-codex-mcp.sh
```

List configured Codex MCP servers:

```bash
codex mcp list
```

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
    "path": "/path/to/inkscape",
    "version": "Inkscape 1.x"
  },
  "inkstitch": {
    "available": true,
    "app_path": "/path/to/inkstitch.app",
    "binary_path": "/path/to/inkstitch",
    "match_count": 289
  },
  "recommendations": ["Environment is ready for Ink/Stitch-backed tools."]
}
```

This tool checks common Inkscape and Ink/Stitch install locations and reports whether Ink/Stitch-backed preview/export tools are available.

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
  "max_colors": 6,
  "max_dimension": 160,
  "remove_background": true
}
```

Output:

```json
{
  "vectorized": true,
  "output_path": "examples/simple-logo.vectorized.svg",
  "colors": ["#1f77b4", "#d62728"],
  "rectangles": 42,
  "errors": []
}
```

This creates a layered SVG with one Inkscape layer per reduced color. It is intended for logos and flat artwork first; complex photos may need manual cleanup.

### `create_image_operator_package`

Input:

```json
{
  "path": "examples/simple-logo.png",
  "output_dir": "examples/simple-logo-embroidery",
  "formats": ["dst", "pes"],
  "max_colors": 6,
  "max_dimension": 160
}
```

This is the image-entry workflow. It writes a vectorized SVG, then produces the same cleaned SVG, previews, DST/PES files, and operator reports as `create_operator_package`.

## Example MCP Config

Use absolute paths in MCP client config so the server starts reliably regardless of the client's working directory. Replace `/absolute/path/to/uv` and `/absolute/path/to/embroidery-mcp` with paths from your machine:

```json
{
  "mcpServers": {
    "embroidery-mcp": {
      "command": "/absolute/path/to/uv",
      "args": [
        "--directory",
        "/absolute/path/to/embroidery-mcp",
        "run",
        "embroidery-mcp"
      ]
    }
  }
}
```

You can usually find the `uv` path with:

```bash
command -v uv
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
