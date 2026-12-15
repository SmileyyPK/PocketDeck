"""Loopback-only UI integration and screenshots. Requires Playwright + Pillow."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect
from pocketdeck.core import Deck
from pocketdeck.__main__ import serve


def check(tmp, pw):
    deck=Deck(Path(tmp)/'profiles.json',run=lambda _:None)
    desktop=serve('127.0.0.1',deck,True)
    phone=serve('127.0.0.1',deck,False)
    desktop.url='http://'+phone.host
    browser=pw.chromium.launch()
    try:
        page=browser.new_page(viewport={'width':1280,'height':860})
        page.goto('http://'+desktop.host+'/#admin='+deck.admin)
        expect(page.locator('canvas')).to_be_visible()
        mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True)
        mobile.goto(desktop.url+'/#join='+deck.invite)
        code=mobile.locator('.clock').inner_text()
        expect(page.locator('#pair .clock')).to_have_text(code)
        page.get_by_text('Approve',exact=True).click()
        mobile.locator('.tile', has_text='Start / pause').tap()
        expect(mobile.locator('#clock')).to_have_class('clock live')
        page.locator('.tile').first.click()
        page.locator('#label').fill('Back')
        page.get_by_text('Save',exact=True).click()
        expect(mobile.locator('.tile').first).to_contain_text('Back')
        out=Path('build/shots')
        out.mkdir(parents=True,exist_ok=True)
        for i in [1,2]:
            if i==2:
                mobile.get_by_text('Media',exact=True).tap()
                expect(page.locator('.tile')).to_have_count(3)
            page.screenshot(path=out/f'pocketdeck-{i}.jpg',quality=92)
        page.get_by_text('Disconnect',exact=True).click()
        expect(mobile.locator('main')).to_contain_text('Scan a fresh')
    finally:
        browser.close()
        for server in (desktop,phone):
            server.shutdown()
            server.server_close()


if __name__=='__main__':
    with TemporaryDirectory() as tmp,sync_playwright() as pw:
        check(tmp,pw)
