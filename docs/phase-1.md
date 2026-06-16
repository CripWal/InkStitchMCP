# Phase 1 Plan

## Goal

Create the smallest useful Embroidery MCP server: one stdio MCP server with working SVG validation, cleanup, readiness simulation, environment checks, preview generation, and embroidery export.

## Milestones

1. Python project scaffold
2. Minimal MCP server
3. `validate_svg` tool
4. `cleanup_svg` tool
5. `simulate_design` tool
6. `check_environment` tool
7. `generate_preview` tool
8. `export_embroidery` tool
9. MCP smoke test
10. Tests and sample files
11. README setup instructions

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

This phase does not assign stitches automatically or vectorize bitmap artwork.
