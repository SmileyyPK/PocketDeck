import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pocketdeck.core import Deck


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "profiles.json"
        self.now = 0
        self.actions = []
        self.deck = Deck(self.path, clock=lambda: self.now, run=self.actions.append)

    def admin(self, op, **args):
        return self.deck.request(self.deck.admin, dict(op=op, **args), True)

    def join(self, role="control"):
        invite = self.admin("invite")["invite"]
        ticket = self.deck.request(invite, dict(op="join"))
        self.admin("approve", code=ticket["code"], role=role, remember=True)
        return ticket["key"]

    def test_roles_and_revocation(self):
        editor, viewer, phone = self.join("edit"), self.join("view"), self.join()
        self.deck.request(editor, dict(op="save", config=self.deck.config, rev=0))
        tap = dict(op="tap", seq=1, index=1, rev=1)
        with self.assertRaises(PermissionError):
            self.deck.request(viewer, tap)
        for key in (editor, phone):
            self.deck.request(key, tap)
        self.assertEqual(self.actions, ["next", "next"])
        self.admin("disconnect", device=self.admin("state")["devices"][0]["id"])
        with self.assertRaises(PermissionError):
            self.deck.request(editor, dict(op="state"))
        self.assertEqual(self.deck.request(phone, dict(op="state"))["seq"], 1)
        self.assertFalse(Deck(self.path).devices.entries)

    def test_remember(self):
        self.deck.secure = True
        key = self.join()
        self.assertNotIn(key, self.deck.devices.path.read_text())
        self.deck = Deck(self.path)
        self.deck.secure = True
        self.assertTrue(self.deck.request(key, dict(op="state"))["remembered"])
        self.admin("disconnect")
        self.assertFalse(Deck(self.path).devices.entries)

    def test_layout_and_countdown(self):
        from pocketdeck.core import tile, valid

        cfg = self.deck.config
        profile = cfg["profiles"][0]
        profile.update(portrait=[2, 3], landscape=[4, 5], background="#123456")
        profile["tiles"] = [dict(tile("countdown"), minutes=2), dict(tile("folder"), target=1)]
        self.admin("save", config=cfg, rev=0)
        key = self.join()

        def tap(i, n):
            return self.deck.request(key, dict(op="tap", index=i, seq=n, rev=1))

        tap(0, 1)
        self.now += 70
        self.assertEqual(tap(0, 2)["countdown"]["left"], 50)
        self.now += 200
        self.assertEqual(tap(0, 3)["countdown"]["left"], 50)
        self.assertEqual(tap(1, 4)["config"]["selected"], 1)
        self.now += 51
        self.assertEqual(self.admin("state")["countdown"]["left"], 0)
        profile["tiles"][0]["image"] = "bad"
        self.assertFalse(valid(cfg))

    def test_default_media_and_macros(self):
        from pocketdeck.core import tile

        self.assertEqual(len(self.deck.config["profiles"][1]["tiles"]), 3)
        self.deck.secure = True
        phone = self.join()
        recipe = dict(
            name="Example",
            tap=[["down", ""]],
            off=[["up", ""]],
            hold=[["wait", "60"], ["play", ""]],
        )
        self.admin("macros", data={"test": recipe}, rev=0)
        cfg = self.deck.config
        cfg["profiles"][0]["tiles"] = [dict(tile("macro"), macro="test")]
        self.admin("save", config=cfg, rev=1)
        with self.assertRaises(PermissionError):
            self.deck.request(phone, dict(op="macros", data={}, rev=2))
        for seq in range(1, 4):
            result = self.deck.request(
                phone, dict(op="tap", index=0, seq=seq, rev=2, hold=seq == 3)
            )
            self.assertNotIn("macros", result)
            if seq == 3:
                self.admin("cancel")
            self.deck.automation.thread.join(1)
        self.assertEqual(self.actions, ["down", "up"])
        self.assertFalse(self.deck.automation.busy())

    def test_pinned_and_auto(self):
        from pocketdeck.shell import match

        self.deck.config["profiles"][1]["apps"] = "Music, Spotify"
        match(self.deck, "music")
        self.assertEqual(self.deck.config["selected"], 0)
        self.admin("pin", enabled=False)
        match(self.deck, "SPOTIFY")
        self.assertEqual(self.deck.config["selected"], 1)

    def test_pointer_is_session_only(self):
        from unittest.mock import patch

        self.deck.secure = True
        key = self.join()
        event = dict(op="pointerInput", data={"kind": "left"})
        with self.assertRaises(PermissionError):
            self.deck.request(key, event)
        self.admin("pointer", device=self.admin("state")["devices"][0]["id"])
        with patch("pocketdeck.live.pointer") as move:
            self.deck.request(key, event)
            move.assert_called_once_with(event["data"])
        self.deck = Deck(self.path)
        self.deck.secure = True
        with self.assertRaises(PermissionError):
            self.deck.request(key, event)

    def test_socket(self):
        try:
            from wsproto import ConnectionType, WSConnection
            from wsproto.events import Request, TextMessage
        except ImportError:
            self.skipTest("Install wsproto")
        import socket

        from pocketdeck.__main__ import serve

        server = serve("127.0.0.1", self.deck, True)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        ws = WSConnection(ConnectionType.CLIENT)
        with socket.create_connection(server.server_address, timeout=2) as sock:
            sock.sendall(
                ws.send(
                    Request(
                        host=server.host,
                        target="/live",
                        extra_headers=[(b"Origin", ("http://" + server.host).encode())],
                    )
                )
            )
            ws.receive_data(sock.recv(4096))
            list(ws.events())
            sock.sendall(ws.send(TextMessage(data=self.deck.admin)))
            ws.receive_data(sock.recv(4096))
            self.assertEqual(next(ws.events()).data, "refresh")

    def test_integrations(self):
        from unittest.mock import patch

        from pocketdeck.integrations import hub_entry, integration

        with patch.dict(
            "os.environ",
            {
                "POCKETDECK_HA_HOST": "ha.example",
                "POCKETDECK_HA_TOKEN": "test",
                "SMILEYYHUB_DATA_DIR": str(self.path.parent),
            },
        ):
            with patch("pocketdeck.integrations.api") as api:
                integration("hue", "light.desk")
                api.assert_called_once_with(
                    "ha.example",
                    "/api/services/light/toggle",
                    "test",
                    "POST",
                    {"entity_id": "light.desk"},
                )
                with self.assertRaises(ValueError):
                    integration("hue", "switch.desk")
            folder = self.path.parent / "Modules/fastqr"
            folder.mkdir(parents=True)
            (folder / "module.json").write_text('{"entry":"FastQR.exe"}')
            (folder / "FastQR.exe").touch()
            self.assertEqual(hub_entry("fastqr"), str((folder / "FastQR.exe").resolve()))

    def test_share_only_layouts(self):
        from copy import deepcopy

        folder = self.path.parent / "sync"
        a = Deck(self.path, shared=folder)
        b = Deck(self.path.parent / "other/profiles.json", shared=folder)
        cfg = deepcopy(a.config)
        cfg.update(lang="pl", selected=1)
        cfg["profiles"][0]["name"] = "Work"
        a.save(cfg)
        changed = deepcopy(b.config)
        changed["profiles"][0]["name"] = "Conflict"
        with self.assertRaises(ValueError):
            b.save(changed)
        b.shared.pull(b)
        self.assertEqual(b.config["profiles"][0]["name"], "Work")
        self.assertEqual((b.config["selected"], b.config["lang"]), (0, "en"))
        b.shared.path.write_text("broken")
        b.shared.pull(b)
        self.assertTrue(b.shared.error)
        self.assertEqual(b.config["profiles"][0]["name"], "Work")

    def test_extension(self):
        import json

        folder = self.path.parent / "extensions"
        folder.mkdir()
        (folder / "sample.json").write_text(
            json.dumps(
                dict(
                    version=1,
                    actions={"music": dict(name="Music", tap=[["play", ""]], off=[], hold=[])},
                )
            )
        )
        deck = Deck(self.path, run=self.actions.append)
        deck.automation.start("music", False, False)
        deck.automation.thread.join(1)
        self.assertEqual(self.actions, ["play"])
        self.assertEqual(deck.automation.data, {})

    def test_slider(self):
        from unittest.mock import patch

        from pocketdeck.core import tile

        key = self.join()
        self.deck.config["profiles"][0]["tiles"] = [tile("level")]
        with patch("pocketdeck.core.desktop") as action:
            self.deck.request(key, dict(op="tap", index=0, seq=1, rev=0, value=25))
            action.assert_called_once_with("volume", "25")
            with self.assertRaises(ValueError):
                self.deck.request(key, dict(op="tap", index=0, seq=2, rev=0, value=101))

    def test_https_transport(self):
        import json
        import shutil
        import ssl
        import subprocess
        from http.client import HTTPSConnection

        from pocketdeck.__main__ import serve

        if not shutil.which("openssl"):
            self.skipTest("No test certificate generator")
        folder = self.path.parent
        config = folder / "openssl.cnf"
        config.write_text(
            "[req]\ndistinguished_name=dn\nx509_extensions=ext\nprompt=no\n[dn]\nCN=localhost\n[ext]\nsubjectAltName=IP:127.0.0.1\nbasicConstraints=critical,CA:TRUE\n"
        )
        cert, key = folder / "cert.pem", folder / "key.pem"
        subprocess.run(
            [
                "openssl",
                "req",
                "-new",
                "-newkey",
                "rsa:2048",
                "-x509",
                "-days",
                "1",
                "-nodes",
                "-config",
                str(config),
                "-keyout",
                str(key),
                "-out",
                str(cert),
            ],
            check=True,
            capture_output=True,
        )
        from pocketdeck import transport

        self.assertEqual(self.admin("transport", cert="", key="")["error"], "invalidTls")
        self.admin("transport", cert=str(cert), key=str(key), host="localhost")
        ctx, host = transport.load(folder)
        self.assertEqual(host, "localhost")
        self.deck.secure = True
        server = serve("127.0.0.1", self.deck, False, ctx)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        conn = HTTPSConnection(
            *server.server_address, context=ssl.create_default_context(cafile=str(cert)), timeout=3
        )
        self.addCleanup(conn.close)
        conn.request(
            "POST",
            "/api",
            json.dumps({"op": "join"}),
            {
                "Origin": "https://" + server.host,
                "Content-Type": "application/json",
                "X-Deck": self.deck.invite,
            },
        )
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        result = json.loads(response.read())
        self.admin("approve", code=result["code"], remember=True)
        self.assertTrue(self.deck.request(result["key"], dict(op="state"))["remembered"])

    def test_examples_and_incremental_updates(self):
        from pocketdeck.sharing import extensions

        packs = extensions(Path(__file__).parents[1] / "examples")
        self.assertIn("StudySession", packs)
        self.deck.automation.install(packs)
        initial = self.admin("state")
        refresh = self.admin("state", known=initial["rev"])
        self.assertTrue(refresh["unchanged"])
        self.assertNotIn("config", refresh)
        self.admin("save", rev=0, config=dict(self.deck.config, lang="pl"))
        self.assertEqual(self.admin("state", known=0)["config"]["lang"], "pl")

    def test_ui_translation_keys(self):
        import re
        web = Path(__file__).parents[1] / "pocketdeck/web"
        js = "\n".join(p.read_text("utf8") for p in web.glob("*.js") if p.name != "qr.js")
        keys = set(re.findall(r"\b(\w+):\s*\[", js))
        self.assertFalse(set(re.findall(r"\bt\('([A-Za-z]+)'\)", js)) - keys)
