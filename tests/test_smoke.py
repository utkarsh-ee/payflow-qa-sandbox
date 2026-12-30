import re

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.smoke


def test_f01_rbac(ui):
    ui.login("viewer")
    expect(ui.t("pay-submit")).to_be_disabled()
    expect(ui.t("tx-delete-106")).to_be_disabled()


def test_f02_search(app):
    app.h.find("search").fill("zom")
    expect(app.rows()).to_have_count(1)
    expect(app.t("tx-merchant-106")).to_have_text("Zomato")


def test_f03_multi_filter(app):
    app.h.find("currency").select_option("USD")
    app.t("filter-status-Pending").click()
    expect(app.rows()).to_have_count(1)
    expect(app.t("tx-row-105")).to_be_visible()


def test_f04_idempotent_payment(app):
    app.pay("Once Ltd", "10")
    expect(app.t("pay-submit")).to_be_disabled()
    expect(app.t("pay-spinner")).to_be_visible()
    expect(app.t("tx-row-107")).to_be_visible()
    expect(app.t("tx-row-108")).to_have_count(0)


def test_f05_currency(app):
    app.h.find("toggle").click()
    expect(app.t("tx-amount-106")).to_have_text("$5.33")


def test_f06_csv(app):
    with app.page.expect_download() as info:
        app.h.find("export").click()
    assert info.value.suggested_filename == "transactions.csv"
    assert '"Acme, ""Pro"" Supplies"' in info.value.path().read_text(encoding="utf-8")


def test_f07_idle_timeout(app):
    app.page.clock.install()
    app.t("simulate-idle").click()
    app.t("extend-session").click()
    expect(app.t("idle-modal")).to_be_hidden()
    app.t("simulate-idle").click()
    app.page.clock.run_for(31_000)
    expect(app.t("login-view")).to_be_visible()


def test_f08_shadow_ticket(app):
    widget = app.page.locator("payflow-support-widget")
    widget.get_by_test_id("ticket-input").fill("Card declined")
    widget.get_by_test_id("ticket-submit").click()
    app.t("nav-audit").click()
    expect(app.t("audit-list")).to_contain_text("TICKET Card declined")


def test_f09_iframe_gst(app):
    frame = app.page.frame_locator('[data-testid="gst-frame"]')
    frame.get_by_test_id("gst-base").fill("1000")
    expect(frame.get_by_test_id("gst-amount")).to_have_text("180.00")
    expect(frame.get_by_test_id("gst-total")).to_have_text("1180.00")


def test_f10_audit_trail(app):
    app.pay("Audit Co", "5")
    app.t("tx-link-107").click()
    app.t("refund-btn").click()
    expect(app.page).to_have_url(re.compile("#audit$"))
    for action in ("LOGIN", "CREATE_TX", "REFUND"):
        expect(app.t("audit-list")).to_contain_text(action)
