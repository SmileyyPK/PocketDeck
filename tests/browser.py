"""Loopback-only UI integration and screenshots. Requires Playwright + Pillow."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from pocketdeck.__main__ import serve
from pocketdeck.core import Deck


def check(tmp, pw):
    deck = Deck(Path(tmp) / "profiles.json", run=lambda _: None)
    desktop = serve("127.0.0.1", deck, True)
    phone = serve("127.0.0.1", deck, False)
    desktop.url = "http://" + phone.host
    browser = pw.chromium.launch()
    try:
        page = browser.new_page(viewport={"width": 1280, "height": 860})
        page.goto("http://" + desktop.host + "/#admin=" + deck.admin)
        expect(page.locator("canvas")).to_be_visible()
        assert page.locator("#tools button").evaluate_all(
            "buttons => buttons.every(b => b.scrollWidth <= b.clientWidth + 1)"
        )
        page.get_by_placeholder("Find a control").fill("Pomodoro")
        expect(page.locator(".library button:visible")).to_have_count(1)
        page.get_by_placeholder("Find a control").fill("")
        page.locator("#options").click()
        deck.auto_address = "127.0.0.1"
        page.get_by_text("HTTPS settings", exact=True).click()
        page.get_by_text("Set up HTTPS automatically", exact=True).click()
        expect(page.locator("#caQR")).to_be_visible()
        expect(page.locator("#modal code")).to_have_text(re.compile(r"^[A-F0-9:]{95}$"))
        page.get_by_text("OK", exact=True).click()
        page.locator("#options").click()
        page.get_by_text("Spotify", exact=True).click()
        expect(page.locator("#spotifyState")).to_have_text("Disconnected")
        expect(page.locator("#modal code")).to_have_text("http://127.0.0.1:8792/callback")
        page.get_by_text("Cancel", exact=True).click()
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
        mobile.goto(desktop.url + "/#join=" + deck.invite)
        code = mobile.locator(".clock").inner_text()
        expect(page.locator("#pair .clock")).to_have_text(code)
        page.get_by_text("Approve", exact=True).click()
        mobile.locator(".tile", has_text="Start / pause").tap()
        expect(mobile.locator("#clock")).to_have_class("clock live")
        page.locator(".tile").first.click()
        page.locator("#label").fill("Back")
        page.get_by_text("Save", exact=True).click()
        expect(mobile.locator(".tile").first).to_contain_text("Back")
        out = Path("build/shots")
        out.mkdir(parents=True, exist_ok=True)
        for i in [1, 2]:
            if i == 2:
                mobile.get_by_text("Media", exact=True).tap()
                expect(page.locator(".tile")).to_have_count(3)
            page.screenshot(path=out / f"pocketdeck-{i}.jpg", quality=92)
        page.get_by_text("Layout", exact=True).click()
        page.get_by_text("2×3", exact=True).first.click()
        page.get_by_text("Save", exact=True).click()
        expect(mobile.locator(".grid")).to_have_attribute("style", re.compile("repeat\\(2,"))
        page.get_by_text("Templates", exact=True).click()
        page.locator("#modal").get_by_text("Study", exact=True).click()
        expect(mobile.locator(".tile")).to_have_count(6)
        mobile.locator(".tile", has_text="Pomodoro").tap()
        expect(mobile.locator("#count")).to_contain_text("Pomodoro")
        page.get_by_text("Desktop actions", exact=True).click()
        page.get_by_text("New macro", exact=True).click()
        page.locator("#macroName").fill("Study session")
        page.get_by_text("Add step", exact=False).first.click()
        page.locator(".step select").first.select_option("focus")
        page.get_by_text("Save", exact=True).click()
        expect(page.locator("#modal")).not_to_be_visible()
        page.get_by_text("Add device", exact=True).click()
        expect(page.locator("canvas")).to_be_visible()
        other = browser.new_page(viewport={"width": 430, "height": 845}, has_touch=True)
        other.goto(desktop.url + "/#join=" + deck.invite)
        expect(page.locator("#pair .clock")).to_have_text(other.locator(".clock").inner_text())
        page.locator("#role").select_option("edit")
        page.get_by_text("Approve", exact=True).click()
        expect(other.locator(".tile")).to_have_count(6)
        other.locator("#options").click()
        other.get_by_text("Edit layout", exact=True).click()
        other.locator(".tile").first.click()
        other.locator("#label").fill("Shared")
        other.get_by_text("Save", exact=True).click()
        expect(mobile.locator(".tile").first).to_contain_text("Shared")
        page.get_by_text("Disconnect", exact=True).first.click()
        expect(other.locator(".tile").first).to_contain_text("Shared")
        expect(mobile.locator("main")).to_contain_text("Scan a fresh")
    finally:
        browser.close()
        for server in (desktop, phone):
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        check(tmp, pw)
