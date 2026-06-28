# Embroidery MCP Quickstart

This package runs locally as an Inkscape extension, CLI backend, or optional MCP server. VTracer handles PNG/JPG vectorization without an agent.

## Requirements

- macOS
- Python 3.12+
- uv
- Inkscape
- Ink/Stitch installed in Inkscape
- Codex CLI if registering with Codex

Verify:

```bash
python --version
uv --version
/Applications/Inkscape.app/Contents/MacOS/inkscape --version
```

## Install

From this repo:

```bash
uv sync
uv run pytest
uv run embroidery-mcp-smoke
```

Register with Codex:

```bash
./scripts/install-codex-mcp.sh
```

Or register manually:

```bash
codex mcp add embroidery-mcp -- "$(command -v uv)" --directory "$(pwd)" run embroidery-mcp
```

Install the Inkscape extension on macOS:

```bash
./scripts/install-inkscape-extension.sh
```

Restart Inkscape. Import and select an image, then choose `Extensions > Embroidery MCP > Vectorize Selected Image`.

## Use

Run the MCP server:

```bash
uv run embroidery-mcp
```

Main MCP workflows:

- `create_operator_package`: SVG to cleaned SVG, preview, stitch-plan SVG, DST, PES, reports
- `create_image_operator_package`: PNG/JPG to layered SVG, then the same operator package

Default package output:

- If `output_dir` is provided, files are written there.
- Otherwise files are written beside the input as `<input-stem>-embroidery/`.

## v1 Limits

- Best for SVG files and flat logo-style PNG/JPG artwork.
- Complex photos need manual cleanup.
- Stitch assignment is recommendation-only; v1 does not write custom Ink/Stitch stitch parameters.
