# Phase 1 Plan

## Goal

Create the smallest useful Embroidery MCP server: one stdio MCP server with working SVG validation and cleanup tools.

## Milestones

1. Python project scaffold
2. Minimal MCP server
3. `validate_svg` tool
4. `cleanup_svg` tool
5. Tests and sample files
6. README setup instructions

## Local Verification

Install dependencies:

```bash
uv sync
```

Run tests:

```bash
uv run pytest
```

Start the server:

```bash
uv run embroidery-mcp
```

## Non-Goals

This phase does not run Inkscape, run Ink/Stitch, generate previews, assign stitches, or export embroidery machine files.
