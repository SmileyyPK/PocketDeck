"""Loopback HTTPS + multi-touch + real DSU output. No OS driver needed."""

import socket
import struct
import subprocess
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from pocketdeck import dsu, transport
from pocketdeck.__main__ import serve
from pocketdeck.core import Deck


def check(tmp, pw):
    cert, key = tmp / "test.pem", tmp / "test.key"
    subprocess.run(
        [
            "openssl",
            "req",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-x509",
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        capture_output=True,
        check=True,
    )
    deck = Deck(tmp / "test.json", run=lambda _: None)
    deck.secure = True
    local = serve("127.0.0.1", deck, True)
    phone = serve("127.0.0.1", deck, False, transport.context(cert, key))
    local.url = "https://" + phone.host
    browser = pw.chromium.launch()
    client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client.settimeout(2)
    try:
        page = browser.new_page(viewport={"width": 1280, "height": 920})
        mobile = browser.new_page(
            viewport={"width": 844, "height": 390}, has_touch=True, ignore_https_errors=True
        )
        for tab in (page, mobile):
            tab.on("pageerror", lambda e: print("JS error", e, flush=True))
            tab.on(
                "requestfailed",
                lambda r: print(
                    "Failed", r.url.split("/")[-1].split("#")[0], r.failure, flush=True
                ),
            )
            tab.set_default_timeout(8000)
        page.goto("http://" + local.host + "/#admin=" + deck.admin)
        mobile.goto(local.url + "/#join=" + deck.invite)
        page.get_by_text("Approve", exact=True).click()
        page.locator("#pair").get_by_text("Gamepad", exact=True).click()
        page.locator("#padOutput").select_option("dsu")
        with patch("pocketdeck.gamepad.output", side_effect=lambda *_: dsu.DSUPad(0)):
            page.get_by_text("Enable for this phone", exact=True).click()
            mobile.locator("#launchPad").tap()
        expect(mobile.locator("#padLink")).to_have_text("Connected")

        def shot(name):
            mobile.screenshot(path="build/shots/gamepad-" + name + ".png")
            assert mobile.locator("#controller").evaluate(
                "el=>el.scrollHeight<=el.clientHeight+1 && el.scrollWidth<=el.clientWidth+1"
            )

        shot("xbox")
        assert mobile.locator(".stick").first.bounding_box()["height"] > 70
        session = mobile.context.new_cdp_session(mobile)

        def point(css, i, offset=0):
            rect = mobile.locator(css).bounding_box()
            return dict(
                id=i,
                x=rect["x"] + rect["width"] * (0.5 + offset),
                y=rect["y"] + rect["height"] * 0.5,
            )

        points = [point('[data-stick="0"]', 1, 0.4), point('[data-pad-key="0"]', 2)]
        session.send("Input.dispatchTouchEvent", dict(type="touchStart", touchPoints=points))
        mobile.wait_for_timeout(150)
        addr = deck.gamepad.pad.sock.getsockname()
        request = bytearray(struct.pack("<4sHHIII8x", b"DSUC", 1001, 12, 0, 42, dsu.DATA))
        struct.pack_into("<I", request, 8, zlib.crc32(request))
        client.sendto(request, addr)
        packet = client.recv(128)
        shot("held")
        assert len(packet) == 100 and packet[37] == 32 and packet[40] == 255, packet[36:44]
        session.send("Input.dispatchTouchEvent", dict(type="touchEnd", touchPoints=[]))
        mobile.wait_for_timeout(150)
        assert not any(deck.gamepad.pad.frame)
        mobile.locator("#padExit").tap()
        page.locator("#pair").get_by_text("Gamepad", exact=True).click()
        page.locator("#padLayout").select_option("ps")
        with patch("pocketdeck.gamepad.output", side_effect=lambda *_: dsu.DSUPad(0)):
            page.get_by_text("Enable for this phone", exact=True).click()
            for _ in range(80):
                if mobile.evaluate("() => state.gamepad?.layout") == "ps":
                    break
                mobile.wait_for_timeout(100)
            else:
                raise AssertionError("Phone did not receive PlayStation layout")
        mobile.locator("#launchPad").tap()
        expect(mobile.locator("#padLink")).to_have_text("Connected")
        expect(mobile.locator("#controller.ps")).to_be_visible()
        shot("ps")
        mobile.set_viewport_size({"width": 390, "height": 844})
        shot("portrait")
        page.locator("#pair").get_by_text("Gamepad", exact=True).click()
        page.get_by_text("Disable gamepad", exact=True).click()
        expect(mobile.locator("#controller")).to_have_count(0)
        expect(mobile.locator("#launchPad")).to_have_count(0)
    finally:
        client.close()
        browser.close()
        deck.gamepad.close()
        for server in (phone, local):
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        check(Path(tmp), pw)
