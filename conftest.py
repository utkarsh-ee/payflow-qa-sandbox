import base64
import functools
import logging
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import pytest_html

from framework.healer import Healer
from pages.dashboard import Dashboard

ROOT = Path(__file__).parent
SHOTS = ROOT / "reports" / "screenshots"
log = logging.getLogger("run")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def pytest_addoption(parser):
    parser.addoption("--no-heal", action="store_true", help="Disable locator self-healing")


@pytest.fixture(scope="session")
def base_url(pytestconfig):
    """Use --base-url if given; otherwise serve ./app on a free port."""
    configured = pytestconfig.getoption("base_url")
    if configured:
        yield configured.rstrip("/")
        return
    handler = functools.partial(QuietHandler, directory=str(ROOT / "app"))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {**browser_context_args, "timezone_id": "Asia/Kolkata", "accept_downloads": True}


@pytest.fixture
def evidence(page):
    logs = {"console": [], "page_errors": [], "failed_requests": []}
    page.on("console", lambda m: logs["console"].append(f"[{m.type}] {m.text}"))
    page.on("pageerror", lambda e: logs["page_errors"].append(str(e)))
    page.on("requestfailed", lambda r: logs["failed_requests"].append(f"{r.method} {r.url}"))
    return logs


@pytest.fixture
def healer(page, pytestconfig):
    return Healer(page, enabled=not pytestconfig.getoption("--no-heal"))


@pytest.fixture
def ui(page, healer, evidence):
    return Dashboard(page, healer)


@pytest.fixture
def app(ui, evidence):
    yield ui.login()
    assert not evidence["page_errors"], f"Uncaught JavaScript errors: {evidence['page_errors']}"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" and not (report.when == "setup" and report.failed):
        return
    page = item.funcargs.get("page")
    if page is None:
        return
    extras = getattr(report, "extras", [])
    name = re.sub(r"\W+", "_", item.nodeid)
    try:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=SHOTS / f"{name}.png", full_page=True)
        extras.append(pytest_html.extras.png(
            base64.b64encode((SHOTS / f"{name}.png").read_bytes()).decode()))
        extras.append(pytest_html.extras.text(page.url, name="URL"))
        if report.outcome != "passed":
            extras.append(pytest_html.extras.text(page.content(), name="DOM"))
    except Exception as exc:  # evidence capture must never change a test result
        log.error("Evidence capture failed for %s: %s", item.nodeid, exc)
    logs = dict(item.funcargs.get("evidence") or {})
    healer = item.funcargs.get("healer")
    logs["healing"] = healer.events if healer else []
    for title, lines in logs.items():
        if lines:
            extras.append(pytest_html.extras.text("\n".join(lines), name=title))
    if call.excinfo:
        log.info("%s %s: %s", "XFAIL" if hasattr(report, "wasxfail") else report.outcome.upper(), item.nodeid, call.excinfo.exconly())
    else:
        log.info("%s %s", report.outcome.upper(), item.nodeid)
    report.extras = extras
