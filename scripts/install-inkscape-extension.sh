#!/bin/zsh
set -euo pipefail

project_root="$(cd "$(dirname "$0")/.." && pwd)"
extension_source="$project_root/inkscape_extension"
extension_target="$HOME/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/embroidery-mcp"
export UV_CACHE_DIR="${UV_CACHE_DIR:-${TMPDIR:-/tmp}/embroidery-mcp-uv-cache}"

cd "$project_root"
uv sync

mkdir -p "$extension_target"
ln -sfn "$extension_source/embroidery_mcp_vectorize.inx" "$extension_target/embroidery_mcp_vectorize.inx"
ln -sfn "$extension_source/embroidery_mcp_vectorize.py" "$extension_target/embroidery_mcp_vectorize.py"
ln -sfn "$project_root/.venv/bin/embroidery-mcp-extension-backend" "$extension_target/embroidery-mcp-extension-backend"

echo "Installed Embroidery MCP into:"
echo "$extension_target"
echo "Restart Inkscape, then use Extensions > Embroidery MCP > Vectorize Selected Image."
