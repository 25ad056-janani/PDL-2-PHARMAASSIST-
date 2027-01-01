import sys
import threading
from pathlib import Path

import pytest
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def serve(app):
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


@pytest.fixture(scope="session")
def demo_url():
    from preview import app
    server, url = serve(app)
    yield url
    server.shutdown()


@pytest.fixture(scope="session")
def live_url(tmp_path_factory):
    """The real backend (temporary database) with this frontend attached."""
    if not (ROOT.parent / "PharmaAssist" / "app.py").exists():
        pytest.skip("backend folder PharmaAssist not found next to the frontend")
    from run_with_backend import build
    from routes import auth
    tmp = tmp_path_factory.mktemp("live")
    app = build({"SECRET_KEY": "test-only", "DATABASE": str(tmp / "t.db"),
                 "UPLOAD_FOLDER": str(tmp / "uploads"), "INSTANCE_DIR": tmp, "SEED_SAMPLE_DATA": True})
    with app.app_context():
        auth.create_user("Live Admin", "admin@example.com", "Testpass123", "admin")
    server, url = serve(app)
    yield url + "/app"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as p:
        chromium = p.chromium.launch()
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1366, "height": 850})
    tab = context.new_page()
    tab.set_default_timeout(8000)
    tab.problems = []
    tab.on("pageerror", lambda e: tab.problems.append(str(e)))
    tab.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
           and tab.problems.append(m.text))
    yield tab
    context.close()
    assert not tab.problems, tab.problems
