<img src="images/banner.png" alt="PayFlow QA Sandbox" width="100%">

# 💳 PayFlow Enterprise QA Sandbox

<p>
<a href="https://utkarsh-ee.github.io/payflow-qa-sandbox/"><img src="https://img.shields.io/badge/Live%20test%20environment-3d8f1f?style=for-the-badge" alt="Live test environment"></a>
<img src="https://img.shields.io/badge/Playwright-1f6fd1?style=for-the-badge" alt="Playwright">
<img src="https://img.shields.io/badge/Pytest-8a3fc9?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest">
<img src="https://img.shields.io/badge/JavaScript-d06a12?style=for-the-badge&logo=javascript&logoColor=white" alt="JavaScript">
<img src="https://img.shields.io/badge/Seeded%20bugs-10-c62828?style=for-the-badge" alt="10 seeded bugs">
</p>

**PayFlow** is a lightweight, single-page FinTech checkout and transaction management sandbox built specifically to benchmark end-to-end UI and API test automation frameworks.

Designed to replicate real-world engineering challenges rather than basic static forms, the application simulates asynchronous API delays (`200ms–1200ms`), role-based access control (RBAC), open Shadow DOM web components, embedded `<iframe>` widgets, and 10 deliberately seeded production defects, including async race conditions, IEEE 754 floating-point precision leaks, stored XSS, and event listener memory leaks.

> [!WARNING]
> The application and test suite have not been executed. Treat expected results as design intent until you run them.

## 🟩 1. Setup

1. Put `index.html` and `test_payflow.py` in the same folder.
2. Serve the folder: `python -m http.server 8000`
3. Open `http://localhost:8000/index.html`
4. To test: `pip install pytest-playwright`, then `playwright install chromium`
5. Run: `pytest test_payflow.py --base-url http://localhost:8000`

### 🔑 Logins

|Role|Email|Password|Access|
|-|-|-|-|
|👑 Admin|`admin@payflow.io`|`Admin@123`|Create, delete and refund|
|👀 Viewer|`viewer@payflow.io`|`View@123`|Create, delete, refund and promo buttons disabled|

## 🟦 2. Architecture

|Part|Description|
|-|-|
|UI|Embedded CSS and vanilla JavaScript with no external dependencies|
|Routing|`#dashboard`, `#tx/:id`, `#audit`|
|Storage|`localStorage` key `payflow` holds transactions, audit entries and role|
|API|`fetch('/api/v1/*')` tries the network first, then falls back to `MockApiService` on 404 or 501|
|Shadow DOM|Open root in `<payflow-support-widget>`|
|iFrame|GST calculator supplied through `srcdoc`|

> [!NOTE]
> Because of the fallback, `page.route()` can fulfil any request, but a mocked 404 or 501 is replaced by the built-in mock.

### 🔌 API endpoints

|Method and path|Action|Mock delay|
|-|-|-|
|`GET /api/v1/transactions`|List, with `status`, `currency`, `q`, `date`|Completed 1200 ms, Failed 200 ms, otherwise 250 to 1200 ms|
|`POST /api/v1/transactions`|Create|1000 ms|
|`POST /api/v1/transactions/{id}/refund`|Refund|250 to 1200 ms|
|`DELETE /api/v1/transactions/{id}`|Delete|250 to 1200 ms|

## 🟪 3. Features

|#|Feature|Behaviour|
|-|-|-|
|1|🔐 Role-based login|Admin and viewer roles|
|2|🔎 Search|Merchant or TXN ID, 350 ms debounce|
|3|🎛️ Filters|Status, currency and date together|
|4|💸 Payment form|Submit disabled with spinner while creating|
|5|💱 Currency toggle|Table and selected total, 1 USD = 84.50 INR|
|6|📤 CSV export|Filtered rows to `transactions.csv`, commas and quotes escaped|
|7|⏱️ Idle timeout|30-second countdown, extend or be signed out|
|8|🎫 Support ticket|Submission appears in the audit log|
|9|🧮 GST calculator|18% GST and total|
|10|📜 Audit trail|Timestamped LOGIN, CREATE_TX, REFUND, DELETE_TX, TICKET|

The audit trail is append-only in the UI. It is not tamper-proof, because anyone can edit `localStorage`.

## 🟧 4. Locator map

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

## 🟥 5. Bug registry

🔴 Critical · 🟠 High · 🟡 Medium

|ID|Severity|Root cause|Steps|Expected|Actual|
|-|-|-|-|-|-|
|BUG-01|🟠 High|Status loads skip the sequence guard|Click Completed, then Failed|Failed rows|Completed rows|
|BUG-02|🟡 Medium|Unrounded float sum|Create and select 0.10 and 0.20 INR|₹0.30|₹0.30000000000000004|
|BUG-03|🔴 Critical|`payTotal *= .8` repeats|Enter 100, apply FINTECH20 twice|80.00|64.00|
|BUG-04|🟠 High|UTC date slice|Filter 2026-12-15|TXN-103 shown|TXN-103 hidden|
|BUG-05|🟠 High|`viewCache` not invalidated on refund|Refund TXN-101, go back|Refunded|Completed|
|BUG-06|🔴 Critical|Note assigned to `innerHTML`|Open a note containing markup|Literal text|DOM nodes|
|BUG-07|🟡 Medium|`page` not clamped|Delete TXN-101 on page 2|Page 1 of 1|Page 2 of 1|
|BUG-08|🟠 High|401 swallowed|Simulate expiry, create payment|Login or error|Console error only|
|BUG-09|🟡 Medium|Missing `trim()`|Submit a merchant of spaces|Rejected|Row created|
|BUG-10|🟡 Medium|Listener added on each open|Open modal 3 times, download|1 file|3 files|

## 🟩 6. Automated Test Suite

The end-to-end Playwright + Pytest automation suite for this sandbox lives in a separate repository:
**Automated Playwright + Pytest suite:** [[utkarsh-ee/payflow-e2e-tests](https://github.com](https://github.com/utkarsh-ee/payflow-e2e-tests.git))

## 🟦 7. Managing expected failures

* `strict=True` makes a fixed bug fail as `XPASS`, so remove its marker once fixed.
* `raises=AssertionError` stops other error types, such as timeouts from broken clicks, counting as the known bug.
* `pytest --runxfail` shows the real failure messages.

## 🟪 8. Coverage gaps

The smoke tests cover features 1, 6, 8 and 9 only. Add tests for features 2, 3, 4, 5, 7 and 10 before using the suite as a release gate.

<img src="images/footer.png" alt="Code garden" width="100%">
