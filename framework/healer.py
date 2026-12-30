"""Locator self-healing. It repairs HOW an element is found, never WHAT is asserted."""
import json
import logging
import time
from pathlib import Path

log = logging.getLogger("healer")
REGISTRY = json.loads((Path(__file__).parent / "locators.json").read_text())


class Healer:
    def __init__(self, page, enabled=True, timeout=3.0):
        self.page, self.enabled, self.timeout = page, enabled, timeout
        self.events = []

    def _build(self, strategy):
        kind, value, *name = strategy
        if kind == "testid":
            return self.page.get_by_test_id(value)
        if kind == "css":
            return self.page.locator(value)
        if kind == "placeholder":
            return self.page.get_by_placeholder(value, exact=True)
        if kind == "role":
            return self.page.get_by_role(value, name=name[0], exact=True)
        raise ValueError(f"Unknown strategy: {kind}")

    def find(self, key):
        primary, *fallbacks = REGISTRY[key]
        locator = self._build(primary)
        deadline = time.monotonic() + self.timeout
        while time.monotonic() < deadline:
            if locator.count() == 1:
                return locator
            self.page.wait_for_timeout(100)
        for strategy in fallbacks if self.enabled else []:
            candidate = self._build(strategy)
            if candidate.count() == 1:  # ambiguous matches are never accepted
                event = f"HEALED '{key}': {primary} -> {strategy}"
                self.events.append(event)
                log.warning(event)
                return candidate
        raise AssertionError(f"Element '{key}' not found (healing {'on' if self.enabled else 'off'})")
