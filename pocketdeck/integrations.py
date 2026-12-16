"""Optional desktop integrations. Never send provider settings to the panel."""

import base64
import http.client
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

KINDS = (
    "hub",
    "obsScene",
    "obsRecord",
    "obsSource",
    "obsMic",
    "home",
    "hue",
    "spotifyPlay",
    "spotifyPause",
    "noteOpen",
)


def hub_entry(module):
    if not re.fullmatch("[a-z0-9_-]+", module):
        raise ValueError
    base = (
        Path.home() / "Library/Application Support"
        if sys.platform == "darwin"
        else Path(os.getenv("LOCALAPPDATA", ""))
    )
    folder = Path(os.environ.get("SMILEYYHUB_DATA_DIR", base / "SmileyyHub")) / "Modules" / module
    name = json.loads((folder / "module.json").read_text("utf8"))["entry"]
    path = (folder / name).resolve()
    if (
        path.parent != folder.resolve()
        or path.suffix.lower() not in (".app", ".exe")
        or not path.exists()
    ):
        raise ValueError
    return str(path)


def api(host, route, token, method="GET", payload=None):
    connection = http.client.HTTPSConnection(host, timeout=4)
    try:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        connection.request(
            method, route, json.dumps(payload) if payload is not None else None, headers
        )
        response = connection.getresponse()
        if response.status not in (200, 201, 204):
            raise OSError("Service unavailable")
        raw = response.read(1048576)
        return json.loads(raw) if raw else {}
    finally:
        connection.close()


def integration(kind, value):
    from .automation import desktop

    if kind == "hub":
        return desktop("path", hub_entry(value))
    if kind == "noteOpen":
        import webbrowser
        from urllib.parse import quote

        if not webbrowser.open("obsidian://open?file=" + quote(value, safe="")):
            raise OSError
        return
    if kind in ("home", "hue"):
        domain = value.partition(".")[0]
        if not re.fullmatch(r"(light|switch|scene|fan)\.[a-z0-9_]+", value) or (
            kind == "hue" and domain != "light"
        ):
            raise ValueError
        action = "turn_on" if domain == "scene" else "toggle"
        host = os.environ["POCKETDECK_HA_HOST"]
        return api(
            host,
            f"/api/services/{domain}/{action}",
            os.environ["POCKETDECK_HA_TOKEN"],
            "POST",
            {"entity_id": value},
        )
    if kind in ("spotifyPlay", "spotifyPause"):
        action = "play" if kind == "spotifyPlay" else "pause"
        return api(
            "api.spotify.com",
            "/v1/me/player/" + action,
            os.environ["POCKETDECK_SPOTIFY_TOKEN"],
            "PUT",
        )
    import obsws_python

    with obsws_python.ReqClient(
        host="127.0.0.1", port=4455, password=os.environ["POCKETDECK_OBS_PASSWORD"], timeout=4
    ) as obs:
        if kind == "obsScene":
            obs.set_current_program_scene(value)
        elif kind == "obsRecord":
            obs.toggle_record()
        elif kind == "obsMic":
            obs.toggle_input_mute(value)
        elif kind == "obsSource":
            scene, source = value.split("|", 1)
            item = obs.get_scene_item_id(scene, source).scene_item_id
            on = obs.get_scene_item_enabled(scene, item).scene_item_enabled
            obs.set_scene_item_enabled(scene, item, not on)


def artwork(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname != "i.scdn.co":
        return ""
    connection = http.client.HTTPSConnection(parsed.hostname, timeout=4)
    try:
        connection.request("GET", parsed.path)
        response = connection.getresponse()
        image = response.read(65536)
        if response.status == 200 and image.startswith(b"\xff\xd8") and len(image) < 65536:
            return "data:image/jpeg;base64," + base64.b64encode(image).decode()
        return ""
    finally:
        connection.close()


def watch_music(deck):
    token = os.environ.get("POCKETDECK_SPOTIFY_TOKEN")
    previous = None
    cover = ""
    while token and not deck.closed:
        if any(
            t["action"] == "track"
            for t in deck.config["profiles"][deck.config["selected"]]["tiles"]
        ):
            try:
                now = api("api.spotify.com", "/v1/me/player/currently-playing", token)
                track = now.get("item") or {}
                images = track.get("album", {}).get("images", [])
                url = images[-1]["url"] if images else ""
                if previous != url:
                    cover = artwork(url) if url else ""
                    previous = url
                deck.track = dict(
                    title=track.get("name", ""),
                    artist=", ".join(a["name"] for a in track.get("artists", [])),
                    image=cover,
                    position=now.get("progress_ms", 0),
                    duration=track.get("duration_ms", 0),
                )
            except (OSError, ValueError, KeyError, http.client.HTTPException):
                deck.track = {}
        else:
            deck.track = {}
        time.sleep(5)
