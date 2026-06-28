import json
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from embroidery_mcp.extension_backend import main

ROOT = Path(__file__).resolve().parents[1]


def test_inx_descriptor_points_to_extension_script() -> None:
    descriptor = ROOT / "inkscape_extension" / "embroidery_mcp_vectorize.inx"
    root = ElementTree.parse(descriptor).getroot()
    namespace = {"inx": "http://www.inkscape.org/namespace/inkscape/extension"}

    assert root.findtext("inx:name", namespaces=namespace) == "Vectorize Selected Image"
    command = root.find("inx:script/inx:command", namespaces=namespace)
    assert command is not None
    assert command.text == "embroidery_mcp_vectorize.py"
    assert (descriptor.parent / command.text).exists()


def test_extension_backend_vectorizes_image(tmp_path: Path, capsys) -> None:
    source = tmp_path / "source.png"
    output = tmp_path / "output.svg"
    image = Image.new("RGBA", (64, 64), (255, 255, 255, 255))
    for x in range(12, 52):
        for y in range(12, 52):
            image.putpixel((x, y), (45, 90, 180, 255))
    image.save(source)

    exit_code = main(["--input", str(source), "--output", str(output)])
    result = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert result["engine"] == "vtracer"
    assert output.exists()
    assert "groupmode=\"layer\"" in output.read_text(encoding="utf-8")
