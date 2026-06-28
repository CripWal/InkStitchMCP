#!/bin/zsh
set -euo pipefail

project_root="$(cd "$(dirname "$0")/.." && pwd)"
architecture="$(uname -m)"
build_root="$project_root/build/inkscape-extension"
package_root="$build_root/embroidery-mcp"
artifact="$project_root/dist/embroidery-mcp-inkscape-2.0.0-macos-$architecture.zip"
export UV_CACHE_DIR="${UV_CACHE_DIR:-${TMPDIR:-/tmp}/embroidery-mcp-uv-cache}"
export PYINSTALLER_CONFIG_DIR="${PYINSTALLER_CONFIG_DIR:-${TMPDIR:-/tmp}/embroidery-mcp-pyinstaller}"

cd "$project_root"
uv sync --dev
rm -rf "$build_root"
mkdir -p "$package_root/runtime" "$build_root/spec" "$project_root/dist"

uv run pyinstaller \
  --noconfirm \
  --clean \
  --onedir \
  --name embroidery-mcp-extension-backend \
  --specpath "$build_root/spec" \
  --workpath "$build_root/pyinstaller" \
  --distpath "$build_root/binary" \
  --paths "$project_root/src" \
  --collect-all vtracer \
  "$project_root/src/embroidery_mcp/extension_backend.py"

cp "$project_root/inkscape_extension/embroidery_mcp_vectorize.inx" "$package_root/"
cp "$project_root/inkscape_extension/embroidery_mcp_vectorize.py" "$package_root/"
cp -R "$build_root/binary/embroidery-mcp-extension-backend/." "$package_root/runtime/"
cp "$project_root/LICENSE" "$package_root/"
cp "$project_root/packaging/macos/install.command" "$package_root/"
chmod +x "$package_root/install.command"

rm -f "$artifact"
ditto -c -k --keepParent "$package_root" "$artifact"
echo "$artifact"
