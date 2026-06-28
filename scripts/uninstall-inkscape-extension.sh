#!/bin/zsh
set -euo pipefail

extension_target="$HOME/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/embroidery-mcp"
rm -rf "$extension_target"
echo "Removed Embroidery MCP from Inkscape. Restart Inkscape to refresh the Extensions menu."
