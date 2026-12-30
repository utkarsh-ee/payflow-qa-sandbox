"""Self-tests: the framework checks its own healing behaviour."""
import pytest

from framework.healer import Healer

pytestmark = pytest.mark.healing
BREAK = "document.querySelector('[data-testid=search-input]').removeAttribute('data-testid')"


def test_heals_renamed_test_id(app):
    app.page.evaluate(BREAK)
    healer = Healer(app.page, timeout=0.5)
    healer.find("search").fill("aws")
    assert len(healer.events) == 1 and "HEALED 'search'" in healer.events[0]


def test_healing_can_be_disabled(app):
    app.page.evaluate(BREAK)
    with pytest.raises(AssertionError):
        Healer(app.page, enabled=False, timeout=0.5).find("search")


def test_missing_element_still_fails(app):
    app.page.evaluate("document.querySelector('#q').remove()")
    with pytest.raises(AssertionError):
        Healer(app.page, timeout=0.5).find("search")
