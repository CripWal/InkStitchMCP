# Phase 1 Plan

## Goal

Create the smallest useful Embroidery MCP server: one stdio MCP server with working SVG validation, cleanup, readiness simulation, and environment checks.

## Milestones

1. Python project scaffold
2. Minimal MCP server
3. `validate_svg` tool
4. `cleanup_svg` tool
5. `simulate_design` tool
6. `check_environment` tool
7. MCP smoke test
8. Tests and sample files
9. README setup instructions

## Local Verification

Install dependencies:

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

Start the server:

```bash
/Users/chrisgutierrez/.local/bin/uv run embroidery-mcp
```

## Non-Goals

This phase does not run Inkscape, run Ink/Stitch, generate previews, assign stitches, or export embroidery machine files.
