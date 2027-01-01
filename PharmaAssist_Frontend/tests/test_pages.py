"""Every page renders, and every link and asset it names exists."""
import re

import pytest

from integration import PAGES
from preview import app


@pytest.mark.parametrize("path", [p for p, _, _ in PAGES.values()])
def test_page_renders_and_links_resolve(path):
    client = app.test_client()
    response = client.get(path)
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "{{" not in body and "{%" not in body
    for target in set(re.findall(r'(?:href|src|action)="(/[^"#?]*)', body)):
        assert client.get(target).status_code == 200, target


def test_scripts_use_only_documented_endpoints():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    doc = (root.parent / "PharmaAssist" / "BACKEND_API_DOCUMENTATION.md")
    if not doc.exists():
        pytest.skip("backend documentation not present")
    documented = {re.sub(r"<\w+>", "*", p) for p in re.findall(r"(/api/[\w/<>-]+)", doc.read_text(encoding="utf-8"))}
    used = re.findall(r"""['"`](/api/[^'"`?]+)""", (root / "static/js/api.js").read_text(encoding="utf-8"))
    assert used
    for path in used:
        assert re.sub(r"\$\{\w+\}", "*", path) in documented, path
