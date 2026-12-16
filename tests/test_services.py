import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from pocketdeck.spotify import Player


class Playback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.player = Player(Path(tmp.name))
        self.player.client = "demo"
        self.auth = self.player.oauth = Mock()
        self.auth.validate_token.return_value = dict(access_token="old", refresh_token="refresh")
        self.auth.refresh_access_token.return_value = dict(access_token="new")

    @patch("pocketdeck.integrations.api")
    def test_retry_once(self, api):
        api.side_effect = [PermissionError(), {}]
        self.player.run("spotify", "https://open.spotify.com/playlist/ABC?si=test")
        self.auth.refresh_access_token.assert_called_once_with("refresh")
        api.assert_called_with(
            "api.spotify.com",
            "/v1/me/player/play",
            "new",
            "PUT",
            dict(context_uri="spotify:playlist:ABC"),
        )
        self.player.disconnect()
        self.auth.cache_handler.remove.assert_called_once()
        self.assertEqual(self.player.status, "off")

    @patch("pocketdeck.integrations.api", side_effect=PermissionError)
    def test_stop_after_rejection(self, api):
        for _ in range(2):
            with self.assertRaises(OSError):
                self.player.run("spotifyPause", "")
        self.assertEqual(api.call_count, 2)
        self.assertEqual(self.player.status, "failed")


class LocalAdapters(unittest.TestCase):
    @patch("pocketdeck.companions.sys.platform", "darwin")
    @patch("pocketdeck.companions.ctypes.CDLL")
    def test_brightness(self, load):
        from pocketdeck.companions import brightness

        graphics, service = Mock(), Mock()
        graphics.CGMainDisplayID.return_value = 42
        service.DisplayServicesSetBrightness.return_value = 0
        load.side_effect = [graphics, service]
        brightness(25)
        service.DisplayServicesSetBrightness.assert_called_once_with(42, 0.25)
        with self.assertRaises(ValueError):
            brightness(101)

    def test_pins(self):
        import sqlite3

        from pocketdeck.companions import pin

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(Path, "home", return_value=Path(folder)),
        ):
            clips = Path(folder) / ".clipzy"
            clips.mkdir()
            db = sqlite3.connect(clips / "history.db")
            db.executescript("""CREATE TABLE items(id INTEGER,kind TEXT,pinned INT,last_used INT,text TEXT);
            INSERT INTO items VALUES(1,'text',1,10,'chosen'),(2,'text',0,20,'other'),(3,'image',1,30,'');""")
            db.close()
            self.assertEqual(pin(1), "chosen")
            with self.assertRaises(ValueError):
                pin(2)

    def test_fixed_actions(self):
        from pocketdeck.companions import run

        with patch("pocketdeck.automation.desktop") as invoke:
            run("fastqr", "")
            invoke.assert_called_once_with("shortcut", "ctrl+alt+q")
        with (
            patch("pocketdeck.integrations.hub_entry", return_value="SweepIT.exe"),
            patch("pocketdeck.companions.subprocess.run") as launch,
        ):
            run("sweepit", str(Path.cwd()))
            self.assertEqual(
                launch.call_args.args[0], ["SweepIT.exe", "--dry-run", str(Path.cwd())]
            )

    def test_mailbox(self):
        import threading
        import time

        from companions.control import Mailbox
        from pocketdeck.companions import send, status

        with (
            tempfile.TemporaryDirectory() as folder,
            patch("pocketdeck.companions.mailbox", return_value=Path(folder)),
        ):
            box = Mailbox("downloadly", Path(folder))
            events = []

            def consume():
                for _ in range(50):
                    if (Path(folder) / "downloadly.request").exists():
                        box.poll(events.append, lambda: dict(progress=0.45))
                        return
                    time.sleep(0.01)

            thread = threading.Thread(target=consume)
            thread.start()
            send("downloadly", "resume")
            thread.join(2)
            self.assertEqual(events, ["resume"])
            self.assertEqual(status("downloadly")["progress"], 0.45)

    def test_renew_before_expiry(self):
        from pocketdeck.spotify import manager

        auth = manager("a" * 32)
        info = dict(scope=auth.scope, access_token="stub", refresh_token="demo", expires_at=0)
        with patch.object(
            auth, "refresh_access_token", return_value={"access_token": "renewed"}
        ) as refresh:
            self.assertEqual(auth.validate_token(info)["access_token"], "renewed")
            refresh.assert_called_once_with("demo")
