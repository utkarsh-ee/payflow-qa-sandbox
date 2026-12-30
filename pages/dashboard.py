from playwright.sync_api import expect

USERS = {"admin": ("admin@payflow.io", "Admin@123"), "viewer": ("viewer@payflow.io", "View@123")}


class Dashboard:
    def __init__(self, page, healer):
        self.page, self.h = page, healer

    def t(self, test_id):
        return self.page.get_by_test_id(test_id)

    def login(self, role="admin"):
        email, password = USERS[role]
        self.page.goto("/index.html")
        self.h.find("email").fill(email)
        self.h.find("password").fill(password)
        self.h.find("login").click()
        expect(self.t("tx-row-106")).to_be_visible()
        return self

    def pay(self, merchant, amount, note=""):
        self.h.find("merchant").fill(merchant)
        self.h.find("amount").fill(amount)
        self.h.find("note").fill(note)
        self.h.find("submit").click()

    def rows(self):
        return self.page.locator('[data-testid^="tx-row-"]')
