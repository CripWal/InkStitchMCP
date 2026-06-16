from pathlib import Path

from embroidery_mcp.tools import environment


def test_check_environment_reports_missing_tools(monkeypatch) -> None:
    monkeypatch.setattr(environment.shutil, "which", lambda _: None)
    monkeypatch.setattr(environment, "MACOS_INKSCAPE_BINARY", Path("/missing/inkscape"))
    monkeypatch.setattr(environment, "INKSTITCH_SEARCH_ROOTS", (Path("/missing/extensions"),))

    result = environment.check_environment()

    assert result["ready_for_inkstitch"] is False
    assert result["inkscape"]["available"] is False
    assert result["inkstitch"]["available"] is False
    assert "Install Inkscape or add the Inkscape binary to PATH." in result["recommendations"]
