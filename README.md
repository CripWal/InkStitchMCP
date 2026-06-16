# Embroidery MCP

AI-assisted embroidery digitizing with Inkscape, Ink/Stitch, and MCP.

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

Phase 1 is intentionally smaller: a runnable MCP server with working SVG inspection, cleanup, and readiness simulation tools.

## Current Scope

Implemented:

- Python project scaffold
- MCP stdio server
- `validate_svg` tool
- `cleanup_svg` tool
- `simulate_design` tool
- `check_environment` tool
- `generate_preview` tool
- `export_embroidery` tool
- SVG validation tests
- Example SVG files

Deferred:

- automatic stitch assignment
- image cleanup and vectorization
- richer design analysis

## Requirements

- Python 3.12+
- uv
- Git

Optional for later phases:

- Inkscape
- Ink/Stitch
- Claude Desktop or Codex MCP configuration

Verify local tools:

```bash
python --version
uv --version
git --version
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
/Users/chrisgutierrez/.local/bin/uv run embroidery-mcp-smoke
```

Run the MCP server:

```bash
/Users/chrisgutierrez/.local/bin/uv run embroidery-mcp
```

The server uses stdio transport and is intended to be launched by an MCP client.

Register with Codex:

```bash
codex mcp add embroidery-mcp -- /Users/chrisgutierrez/.local/bin/uv --directory /Users/chrisgutierrez/Projects/InkStitchMCP run embroidery-mcp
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

### `check_environment`

Input:

```json
{}
```

Output:

```json
{
  "ready_for_inkstitch": false,
  "inkscape": {
    "available": true,
    "path": "/Applications/Inkscape.app/Contents/MacOS/inkscape",
    "version": "Inkscape 1.4.4 (dcaf3e7, 2026-05-05)"
  },
  "inkstitch": {
    "available": true,
    "app_path": "/Users/chrisgutierrez/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/inkstitch/inkstitch.app",
    "binary_path": "/Users/chrisgutierrez/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/inkstitch/inkstitch.app/Contents/MacOS/inkstitch",
    "match_count": 279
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

Supported formats: `dst`, `exp`, `jef`, `pes`, `vp3`.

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
- `check_environment`
- `generate_preview`
- `export_embroidery`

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
