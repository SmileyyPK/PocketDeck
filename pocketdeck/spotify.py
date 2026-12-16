"""Desktop-only Spotify authorization. The browser panel never receives provider credentials."""

import json
import os
import re
import secrets
import threading
import time

REDIRECT = "http://127.0.0.1:8792/callback"
SCOPES = "user-read-currently-playing user-modify-playback-state"


def manager(client):
    import keyring
    from spotipy.cache_handler import CacheHandler
    from spotipy.oauth2 import SpotifyPKCE

    class SystemCache(CacheHandler):
        def get_cached_token(self):
            data = keyring.get_password("PocketDeck Spotify", client)
            return json.loads(data) if data else None

        def save_token_to_cache(self, token_info):
            keyring.set_password("PocketDeck Spotify", client, json.dumps(token_info))

        def remove(self):
            if self.get_cached_token():
                keyring.delete_password("PocketDeck Spotify", client)

    return SpotifyPKCE(
        client_id=client,
        redirect_uri=REDIRECT,
        scope=SCOPES,
        state=secrets.token_urlsafe(32),
        cache_handler=SystemCache(),
        requests_timeout=8,
    )


class Player:
    def __init__(self, folder):
        self.path = folder / "spotify.client"
        self.lock = threading.RLock()
        self.client = self.path.read_text().strip() if self.path.exists() else ""
        self.status = "connected" if self.client else "off"
        self.oauth = None
        self.fallback = os.getenv("POCKETDECK_SPOTIFY_TOKEN", "")
        self.retry_after = 0

    def connect(self, client):
        if not isinstance(client, str) or not re.fullmatch("[a-zA-Z0-9]{32}", client):
            raise ValueError
        with self.lock:
            if self.status == "connecting":
                raise ValueError
            self.status = "connecting"

        def authorize():
            try:
                auth = manager(client)
                auth.get_access_token(check_cache=False)
                with self.lock:
                    self.path.parent.mkdir(parents=True, exist_ok=True)
                    self.path.write_text(client, encoding="ascii")
                    self.client, self.oauth, self.status = client, auth, "connected"
                    self.retry_after = 0
            except Exception:
                self.status = "failed"

        threading.Thread(target=authorize, daemon=True).start()

    def disconnect(self):
        with self.lock:
            if self.status == "connecting":
                raise ValueError
            if self.client:
                (self.oauth or manager(self.client)).cache_handler.remove()
            self.path.unlink(missing_ok=True)
            self.client = self.fallback = ""
            self.oauth = None
            self.status = "off"

    def request(self, route, method="GET", payload=None):
        from .integrations import api

        with self.lock:
            if self.status == "connecting" or time.monotonic() < self.retry_after:
                raise OSError

            def call(token):
                return api("api.spotify.com", "/v1/me/player/" + route, token, method, payload)

            if not self.client:
                if not self.fallback:
                    raise OSError
                return call(self.fallback)
            try:
                auth = self.oauth = self.oauth or manager(self.client)
                info = auth.validate_token(auth.cache_handler.get_cached_token())
                if not info:
                    raise OSError
                try:
                    result = call(info["access_token"])
                except PermissionError:
                    info = auth.refresh_access_token(info["refresh_token"])
                    result = call(info["access_token"])
                self.status = "connected"
                return result
            except Exception:
                self.status = "failed"
                self.retry_after = time.monotonic() + 60
                raise OSError("Spotify unavailable") from None

    def run(self, kind, value):
        if kind == "spotify":
            match = re.fullmatch(
                r"(?:spotify:playlist:|https://open\.spotify\.com/playlist/)([a-zA-Z0-9]+)(?:\?.*)?",
                value,
            )
            if not match:
                raise ValueError
            return self.request("play", "PUT", dict(context_uri="spotify:playlist:" + match[1]))
        return self.request("play" if kind == "spotifyPlay" else "pause", "PUT")
