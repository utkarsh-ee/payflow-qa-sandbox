# PayFlow Enterprise QA Sandbox

**Live 24/7 Test Environment:** [https://github.io](https://utkarsh-ee.github.io/payflow-qa-sandbox/)

**PayFlow** is a lightweight, single-page FinTech checkout and transaction management sandbox built specifically to benchmark end-to-end UI and API test automation frameworks.

Designed to replicate real-world engineering challenges rather than basic static forms, the application simulates asynchronous API delays (`200ms–1200ms`), role-based access control (RBAC), open Shadow DOM web components, embedded `<iframe>` widgets, and 10 deliberately seeded production defects—including async race conditions, IEEE 754 floating-point precision leaks, stored XSS, and event listener memory leaks.
****

> The application and test suite have not been executed. Treat expected results as design intent until you run them.

## 1\. Setup

1. Put `index.html` and `test\\\_payflow.py` in the same folder.
2. Serve the folder: `python -m http.server 8000`
3. Open `http://localhost:8000/index.html`
4. To test: `pip install pytest-playwright`, then `playwright install chromium`
5. Run: `pytest test\\\_payflow.py --base-url http://localhost:8000`

### Logins

|Role|Email|Password|Access|
|-|-|-|-|
|Admin|`admin@payflow.io`|`Admin@123`|Create, delete and refund|
|Viewer|`viewer@payflow.io`|`View@123`|Create, delete, refund and promo buttons disabled|

## 2\. Architecture

|Part|Description|
|-|-|
|UI|Embedded CSS and vanilla JavaScript with no external dependencies|
|Routing|`#dashboard`, `#tx/:id`, `#audit`|
|Storage|`localStorage` key `payflow` holds transactions, audit entries and role|
|API|`fetch('/api/v1/\\\*')` tries the network first, then falls back to `MockApiService` on 404 or 501|
|Shadow DOM|Open root in `<payflow-support-widget>`|
|iFrame|GST calculator supplied through `srcdoc`|

Because of the fallback, `page.route()` can fulfil any request, but a mocked 404 or 501 is replaced by the built-in mock.

### API endpoints

|Method and path|Action|Mock delay|
|-|-|-|
|`GET /api/v1/transactions`|List, with `status`, `currency`, `q`, `date`|Completed 1200 ms, Failed 200 ms, otherwise 250 to 1200 ms|
|`POST /api/v1/transactions`|Create|1000 ms|
|`POST /api/v1/transactions/{id}/refund`|Refund|250 to 1200 ms|
|`DELETE /api/v1/transactions/{id}`|Delete|250 to 1200 ms|

## 3\. Features

|#|Feature|Behaviour|
|-|-|-|
|1|Role-based login|Admin and viewer roles|
|2|Search|Merchant or TXN ID, 350 ms debounce|
|3|Filters|Status, currency and date together|
|4|Payment form|Submit disabled with spinner while creating|
|5|Currency toggle|Table and selected total, 1 USD = 84.50 INR|
|6|CSV export|Filtered rows to `transactions.csv`, commas and quotes escaped|
|7|Idle timeout|30-second countdown, extend or be signed out|
|8|Support ticket|Submission appears in the audit log|
|9|GST calculator|18% GST and total|
|10|Audit trail|Timestamped LOGIN, CREATE\_TX, REFUND, DELETE\_TX, TICKET|

The audit trail is append-only in the UI. It is not tamper-proof, because anyone can edit `localStorage`.

## 4\. Locator map

|Area|`data-testid`|
|-|-|
|Views|`login-view`, `dashboard-view`|
|Login|`login-email`, `login-password`, `login-submit`|
|Header|`user-role`, `nav-dashboard`, `nav-audit`, `currency-toggle`, `simulate-idle`, `simulate-401`, `reset-sandbox`, `logout`|
|Filters|`search-input`, `date-filter`, `filter-status-{All,Completed,Pending,Failed}`, `filter-currency`, `export-csv`|
|Payment|`payment-form`, `pay-merchant`, `pay-amount`, `pay-currency`, `pay-note`, `promo-input`, `promo-apply`, `pay-total`, `pay-submit`, `pay-spinner`|
|Table|`tx-table`, `tx-{row,select,link,merchant,amount,status,view,delete}-{id}`, `selected-total`, `loading-skeleton`, `empty-state`, `page-prev`, `page-next`, `page-info`|
|Detail and audit|`tx-detail`, `detail-status`, `tx-note`, `refund-btn`, `audit-list`, `audit-entry`|
|Overlays|`tx-modal`, `modal-title`, `modal-body`, `download-receipt`, `modal-close`, `idle-modal`, `idle-countdown`, `extend-session`, `toast-success`, `toast-error`|
|Shadow DOM|host `support-widget`, then `ticket-input`, `ticket-submit`, `ticket-status`|
|iFrame|frame `gst-frame`, then `gst-base`, `gst-amount`, `gst-total`|

Seed IDs are 101 to 106. Pages hold five rows, so 101 is alone on page 2.

## 5\. Bug registry

|ID|Severity|Root cause|Steps|Expected|Actual|
|-|-|-|-|-|-|
|BUG-01|High|Status loads skip the sequence guard|Click Completed, then Failed|Failed rows|Completed rows|
|BUG-02|Medium|Unrounded float sum|Create and select 0.10 and 0.20 INR|₹0.30|₹0.30000000000000004|
|BUG-03|Critical|`payTotal \\\*= .8` repeats|Enter 100, apply FINTECH20 twice|80.00|64.00|
|BUG-04|High|UTC date slice|Filter 2026-12-15|TXN-103 shown|TXN-103 hidden|
|BUG-05|High|`viewCache` not invalidated on refund|Refund TXN-101, go back|Refunded|Completed|
|BUG-06|Critical|Note assigned to `innerHTML`|Open a note containing markup|Literal text|DOM nodes|
|BUG-07|Medium|`page` not clamped|Delete TXN-101 on page 2|Page 1 of 1|Page 2 of 1|
|BUG-08|High|401 swallowed|Simulate expiry, create payment|Login or error|Console error only|
|BUG-09|Medium|Missing `trim()`|Submit a merchant of spaces|Rejected|Row created|
|BUG-10|Medium|Listener added on each open|Open modal 3 times, download|1 file|3 files|

## 6\. Test suite (`test\\\_payflow.py`)

```python
import re, pytest
from playwright.sync\\\_api import expect

@pytest.fixture(scope="session")
def browser\\\_context\\\_args(browser\\\_context\\\_args):
    return {\\\*\\\*browser\\\_context\\\_args, "timezone\\\_id": "Asia/Kolkata", "accept\\\_downloads": True}

def T(page, i): return page.get\\\_by\\\_test\\\_id(i)

@pytest.fixture
def app(page):
    page.goto("/index.html")
    T(page, "login-email").fill("admin@payflow.io")
    T(page, "login-password").fill("Admin@123")
    T(page, "login-submit").click()
    expect(T(page, "tx-row-106")).to\\\_be\\\_visible()
    return page

def bug(name):
    return pytest.mark.xfail(reason=name, strict=True, raises=AssertionError)

def pay(p, merchant, amount, note=""):
    T(p, "pay-merchant").fill(merchant)
    T(p, "pay-amount").fill(amount)
    T(p, "pay-note").fill(note)
    T(p, "pay-submit").click()

# Smoke
def test\\\_shadow\\\_ticket(app):
    w = app.locator("payflow-support-widget")
    w.get\\\_by\\\_test\\\_id("ticket-input").fill("Card declined")
    w.get\\\_by\\\_test\\\_id("ticket-submit").click()
    T(app, "nav-audit").click()
    expect(T(app, "audit-list")).to\\\_contain\\\_text("TICKET Card declined")

def test\\\_iframe\\\_gst(app):
    f = app.frame\\\_locator('\\\[data-testid="gst-frame"]')
    f.get\\\_by\\\_test\\\_id("gst-base").fill("1000")
    expect(f.get\\\_by\\\_test\\\_id("gst-amount")).to\\\_have\\\_text("180.00")
    expect(f.get\\\_by\\\_test\\\_id("gst-total")).to\\\_have\\\_text("1180.00")

def test\\\_csv(app):
    with app.expect\\\_download() as d:
        T(app, "export-csv").click()
    assert '"Acme, ""Pro"" Supplies"' in d.value.path().read\\\_text(encoding="utf-8")

def test\\\_viewer\\\_rbac(page):
    page.goto("/index.html")
    T(page, "login-email").fill("viewer@payflow.io")
    T(page, "login-password").fill("View@123")
    T(page, "login-submit").click()
    expect(T(page, "pay-submit")).to\\\_be\\\_disabled()
    expect(T(page, "tx-delete-106")).to\\\_be\\\_disabled()

# Regression
@bug("BUG-01")
def test\\\_race(app):
    held = \\\[]
    def row(i, s):
        return dict(id=i, merchant=s, amount=1, cur="INR", status=s,
                    ts="2026-12-20T00:00:00Z", note="")
    def handle(route):
        if "status=Completed" in route.request.url:
            held.append(route)
        else:
            route.fulfill(json={"items": \\\[row(2, "Failed")]})
    app.route(re.compile(r"/api/v1/transactions\\\\?"), handle)
    T(app, "filter-status-Completed").click()
    T(app, "filter-status-Failed").click()
    statuses = app.locator('\\\[data-testid^="tx-status-"]')
    expect(statuses).to\\\_have\\\_text(\\\["Failed"])
    held\\\[0].fulfill(json={"items": \\\[row(1, "Completed")]})
    app.wait\\\_for\\\_timeout(300)  # let the stale response render
    assert statuses.all\\\_text\\\_contents() == \\\["Failed"]

@bug("BUG-02")
def test\\\_float(app):
    for name, amount, i in \\\[("A", "0.10", 107), ("B", "0.20", 108)]:
        pay(app, name, amount)
        T(app, f"tx-select-{i}").check()
    expect(T(app, "selected-total")).to\\\_have\\\_text("₹0.30")

@bug("BUG-03")
def test\\\_promo(app):
    T(app, "pay-amount").fill("100")
    T(app, "promo-input").fill("FINTECH20")
    T(app, "promo-apply").click()
    T(app, "promo-apply").click()
    expect(T(app, "pay-total")).to\\\_have\\\_text("80.00")

@bug("BUG-04")
def test\\\_date(app):
    T(app, "date-filter").fill("2026-12-15")
    expect(T(app, "tx-row-103")).to\\\_be\\\_visible()

@bug("BUG-05")
def test\\\_back(app):
    app.evaluate("location.hash = '#tx/101'")
    T(app, "refund-btn").click()
    expect(app).to\\\_have\\\_url(re.compile("#audit$"))
    app.go\\\_back()
    expect(T(app, "detail-status")).to\\\_have\\\_text("Refunded")

@bug("BUG-06")
def test\\\_xss(app):
    payload = '<img src=x data-xss="true">'
    pay(app, "XSS", "1", payload)
    T(app, "tx-link-107").click()
    expect(T(app, "tx-note")).to\\\_have\\\_text(payload)

@bug("BUG-07")
def test\\\_orphan\\\_page(app):
    T(app, "page-next").click()
    T(app, "tx-delete-101").click()
    expect(T(app, "page-info")).to\\\_have\\\_text("Page 1 of 1")

@bug("BUG-08")
def test\\\_401(app):
    T(app, "simulate-401").click()
    pay(app, "Expired", "10")
    expect(T(app, "login-view")).to\\\_be\\\_visible()

@bug("BUG-09")
def test\\\_blank\\\_merchant(app):
    pay(app, "     ", "10")
    expect(T(app, "toast-error")).to\\\_have\\\_text("Merchant required")

@bug("BUG-10")
def test\\\_listener\\\_leak(app):
    for \\\_ in range(2):
        T(app, "tx-view-106").click()
        T(app, "modal-close").click()
    T(app, "tx-view-106").click()
    files = \\\[]
    app.on("download", files.append)
    with app.expect\\\_download():
        T(app, "download-receipt").click()
    app.wait\\\_for\\\_timeout(500)
    assert len(files) == 1
```

## 7\. Managing expected failures

* `strict=True` makes a fixed bug fail as `XPASS`, so remove its marker once fixed.
* `raises=AssertionError` stops other error types, such as timeouts from broken clicks, counting as the known bug.
* `pytest --runxfail` shows the real failure messages.

## 8\. Coverage gaps

The smoke tests cover features 1, 6, 8 and 9 only. Add tests for features 2, 3, 4, 5, 7 and 10 before using the suite as a release gate.

