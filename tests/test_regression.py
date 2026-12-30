import re

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.regression


def bug(name):
    return pytest.mark.xfail(reason=name, strict=True, raises=AssertionError)


@bug("BUG-01 status filter race")
def test_b01(app):
    held = []

    def row(i, status):
        return dict(id=i, merchant=status, amount=1, cur="INR", status=status,
                    ts="2026-12-20T00:00:00Z", note="")

    def handle(route):
        if "status=Completed" in route.request.url:
            held.append(route)
        else:
            route.fulfill(json={"items": [row(2, "Failed")]})

    app.page.route(re.compile(r"/api/v1/transactions\?"), handle)
    app.t("filter-status-Completed").click()
    app.t("filter-status-Failed").click()
    statuses = app.page.locator('[data-testid^="tx-status-"]')
    expect(statuses).to_have_text(["Failed"])
    held[0].fulfill(json={"items": [row(1, "Completed")]})
    app.page.wait_for_timeout(300)  # let the stale response render
    assert statuses.all_text_contents() == ["Failed"]


@bug("BUG-02 float precision")
def test_b02(app):
    for name, amount, i in [("A", "0.10", 107), ("B", "0.20", 108)]:
        app.pay(name, amount)
        app.t(f"tx-select-{i}").check()
    expect(app.t("selected-total")).to_have_text("₹0.30")


@bug("BUG-03 promo stacking")
def test_b03(app):
    app.h.find("amount").fill("100")
    app.t("promo-input").fill("FINTECH20")
    app.t("promo-apply").click()
    app.t("promo-apply").click()
    expect(app.t("pay-total")).to_have_text("80.00")


@bug("BUG-04 UTC date filter")
def test_b04(app):
    app.t("date-filter").fill("2026-12-15")
    expect(app.t("tx-row-103")).to_be_visible()


@bug("BUG-05 stale route cache")
def test_b05(app):
    app.page.evaluate("location.hash = '#tx/101'")
    app.t("refund-btn").click()
    expect(app.page).to_have_url(re.compile("#audit$"))
    app.page.go_back()
    expect(app.t("detail-status")).to_have_text("Refunded")


@bug("BUG-06 stored HTML injection")
def test_b06(app):
    payload = '<img src=x data-xss="true">'
    app.pay("XSS", "1", payload)
    app.t("tx-link-107").click()
    expect(app.t("tx-note")).to_have_text(payload)


@bug("BUG-07 orphan page")
def test_b07(app):
    app.t("page-next").click()
    app.t("tx-delete-101").click()
    expect(app.t("page-info")).to_have_text("Page 1 of 1")


@bug("BUG-08 silent 401")
def test_b08(app):
    app.t("simulate-401").click()
    app.pay("Expired", "10")
    expect(app.t("login-view")).to_be_visible()


@bug("BUG-09 blank merchant")
def test_b09(app):
    app.pay("     ", "10")
    expect(app.t("toast-error")).to_have_text("Merchant required")


@bug("BUG-10 listener leak")
def test_b10(app):
    for _ in range(2):
        app.t("tx-view-106").click()
        app.t("modal-close").click()
    app.t("tx-view-106").click()
    files = []
    app.page.on("download", lambda d: files.append(d))
    with app.page.expect_download():
        app.t("download-receipt").click()
    app.page.wait_for_timeout(500)
    assert len(files) == 1
