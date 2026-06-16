# Phase 1 Plan

## Goal

Create a finished Embroidery MCP v1: one stdio MCP server that can package SVG files directly and can convert simple PNG/JPG artwork into layered SVG before generating embroidery outputs.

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
12. `vectorize_image` tool
13. `create_image_operator_package` tool
14. MCP smoke test
15. Tests and sample files
16. README setup instructions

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

This phase does not assign stitches automatically. Image vectorization is intentionally simple and best suited for flat logos or artwork, not complex photographs.
