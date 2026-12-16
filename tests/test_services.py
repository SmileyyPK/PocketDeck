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
