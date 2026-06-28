#!/usr/bin/env python3
from __future__ import annotations

import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
from datetime import datetime
from urllib.parse import unquote, urlparse

import inkex
from lxml import etree

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
INKSCAPE_GROUPMODE = "{http://www.inkscape.org/namespaces/inkscape}groupmode"
INKSCAPE_LABEL = "{http://www.inkscape.org/namespaces/inkscape}label"


class EmbroideryMcpVectorize(inkex.EffectExtension):
    def add_arguments(self, pars):
        pars.add_argument("--tab")
        pars.add_argument("--max_dimension", type=int, default=512)
        pars.add_argument("--remove_background", type=inkex.Boolean, default=True)
        pars.add_argument("--background_tolerance", type=int, default=32)
        pars.add_argument("--filter_speckle", type=int, default=8)
        pars.add_argument("--color_precision", type=int, default=6)
        pars.add_argument("--layer_difference", type=int, default=16)
        pars.add_argument("--hierarchical", default="stacked")
        pars.add_argument("--curve_mode", default="spline")
        pars.add_argument("--replace_image", type=inkex.Boolean, default=True)

    def effect(self):
        selected = list(self.svg.selection.values())
        images = [node for node in selected if etree.QName(node).localname == "image"]
        self._log(f"effect selected={len(selected)} images={len(images)}")
        if len(images) != 1:
            raise inkex.AbortExtension("Select exactly one imported PNG or JPG image.")

        image_node = images[0]
        with tempfile.TemporaryDirectory(prefix="embroidery-mcp-inkscape-") as temporary_directory:
            temporary = Path(temporary_directory)
            source = self._materialize_image(image_node, temporary)
            output = temporary / "vectorized.svg"
            self._log(f"materialized source={source}")
            self._run_backend(source, output)
            self._insert_vectorized_svg(image_node, output)
            self._log("inserted vectorized SVG")

    def _materialize_image(self, node, temporary: Path) -> Path:
        href = node.get("href") or node.get(XLINK_HREF)
        if not href:
            raise inkex.AbortExtension("The selected image has no readable source.")
        if href.startswith("data:"):
            header, separator, payload = href.partition(",")
            if not separator or ";base64" not in header:
                raise inkex.AbortExtension("Only base64-embedded images are supported.")
            suffix = ".png" if "png" in header.lower() else ".jpg"
            path = temporary / f"selected{suffix}"
            path.write_bytes(base64.b64decode(payload))
            return path

        parsed = urlparse(href)
        if parsed.scheme == "file":
            path = Path(unquote(parsed.path))
        else:
            path = Path(unquote(href))
            if not path.is_absolute():
                document_path = Path(self.options.input_file).resolve()
                path = document_path.parent / path
        if not path.exists():
            raise inkex.AbortExtension(f"Image file not found: {path}")
        return path

    def _run_backend(self, source: Path, output: Path) -> None:
        command = [
            str(self._backend_path()),
            "--input",
            str(source),
            "--output",
            str(output),
            "--max-dimension",
            str(self.options.max_dimension),
            "--background-tolerance",
            str(self.options.background_tolerance),
            "--filter-speckle",
            str(self.options.filter_speckle),
            "--color-precision",
            str(self.options.color_precision),
            "--layer-difference",
            str(self.options.layer_difference),
            "--hierarchical",
            self.options.hierarchical,
            "--curve-mode",
            self.options.curve_mode,
        ]
        if not self.options.remove_background:
            command.append("--keep-background")
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        self._log(
            f"backend returncode={completed.returncode} output_exists={output.exists()} "
            f"stderr={completed.stderr.strip()}"
        )
        if completed.returncode != 0:
            detail = completed.stderr.strip() or completed.stdout.strip() or "Unknown backend error"
            raise inkex.AbortExtension(f"Embroidery MCP vectorization failed: {detail}")
        try:
            result = json.loads(completed.stdout)
        except json.JSONDecodeError as error:
            raise inkex.AbortExtension("Embroidery MCP backend returned invalid output.") from error
        if not result.get("vectorized") or not output.exists():
            errors = "; ".join(result.get("errors", [])) or "No SVG was generated."
            raise inkex.AbortExtension(errors)

    def _backend_path(self) -> Path:
        configured = os.environ.get("EMBROIDERY_MCP_BACKEND")
        extension_directory = Path(__file__).absolute().parent
        candidates = [
            Path(configured).expanduser() if configured else None,
            extension_directory / "runtime" / "embroidery-mcp-extension-backend",
            extension_directory / "embroidery-mcp-extension-backend",
        ]
        for candidate in candidates:
            if candidate and candidate.is_file() and os.access(candidate, os.X_OK):
                return candidate
        raise inkex.AbortExtension("Embroidery MCP backend is missing. Reinstall the extension package.")

    def _insert_vectorized_svg(self, image_node, output: Path) -> None:
        generated = etree.parse(str(output)).getroot()
        view_box = [float(value) for value in generated.get("viewBox", "").replace(",", " ").split()]
        if len(view_box) != 4 or not view_box[2] or not view_box[3]:
            raise inkex.AbortExtension("Generated SVG has no usable viewBox.")

        x = self.svg.unittouu(image_node.get("x", "0"))
        y = self.svg.unittouu(image_node.get("y", "0"))
        width = self.svg.unittouu(image_node.get("width", str(view_box[2])))
        height = self.svg.unittouu(image_node.get("height", str(view_box[3])))
        scale_x = width / view_box[2]
        scale_y = height / view_box[3]

        group = etree.Element(f"{{{SVG_NS}}}g")
        group.set(INKSCAPE_GROUPMODE, "layer")
        group.set(INKSCAPE_LABEL, "Embroidery MCP vectorized artwork")
        transform = image_node.get("transform", "").strip()
        placement = f"translate({x:g},{y:g}) scale({scale_x:g},{scale_y:g}) translate({-view_box[0]:g},{-view_box[1]:g})"
        group.set("transform", f"{transform} {placement}".strip())
        for child in generated:
            if etree.QName(child).localname != "title":
                group.append(deepcopy(child))

        parent = image_node.getparent()
        parent.insert(parent.index(image_node) + 1, group)
        if self.options.replace_image:
            parent.remove(image_node)

    def _log(self, message: str) -> None:
        log_path = Path.home() / "Library" / "Logs" / "EmbroideryMCP" / "extension.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as stream:
            stream.write(f"{datetime.now().isoformat(timespec='seconds')} {message}\n")


if __name__ == "__main__":
    EmbroideryMcpVectorize().run()
