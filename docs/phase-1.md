# Phase 1 Plan

## Goal

Create a finished SVG-first Embroidery MCP v1: one stdio MCP server that cleans and analyzes SVG files, generates Ink/Stitch previews, exports DST/PES files, and writes operator reports.

## Milestones

1. Python project scaffold
2. Minimal MCP server
3. `validate_svg` tool
4. `cleanup_svg` tool
5. `simulate_design` tool
6. `analyze_design` tool
7. `check_environment` tool
8. `generate_preview` tool
9. `generate_stitch_plan` tool
10. `export_embroidery` tool
11. `create_operator_package` tool
12. MCP smoke test
13. Tests and sample files
14. README setup instructions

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

This phase does not assign stitches automatically or vectorize bitmap artwork. The image pipeline comes after v1.
