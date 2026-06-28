#!/bin/zsh
set -euo pipefail

source_dir="$(cd "$(dirname "$0")" && pwd)"
target_dir="$HOME/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/embroidery-mcp"

mkdir -p "$(dirname "$target_dir")"
if [[ "$source_dir" != "$target_dir" ]]; then
  rm -rf "$target_dir"
  ditto "$source_dir" "$target_dir"
fi

echo "Embroidery MCP is installed."
echo "Restart Inkscape, import and select an image, then choose:"
echo "Extensions > Embroidery MCP > Vectorize Selected Image"
read -r "?Press Return to close."
