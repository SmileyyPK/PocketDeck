"""Desktop-owned named actions. Layouts only refer to opaque IDs."""

import json
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import quote, urlsplit

from . import companions, integrations

KINDS = (
    (
        "wait",
        "shortcut",
        "app",
        "path",
        "url",
        "paste",
        "screenshot",
        "leftDesk",
        "rightDesk",
        "spotify",
        "obsidian",
        "discordMute",
        "discordDeaf",
        "volume",
        "play",
        "up",
        "down",
        "focus",
        "timer",
        "profile",
        "brightness",
        "microphone",
        "sleep",
        "lock",
    )
    + integrations.KINDS
    + companions.KINDS
)


def validate(steps):
    if not isinstance(steps, list) or len(steps) > 24:
        raise ValueError
    for step in steps:
        kind, value = step
        if kind not in KINDS or not isinstance(value, str) or len(value) > 2048:
            raise ValueError
        if kind in ("wait", "volume", "brightness", "profile"):
            limit = dict(wait=600, volume=100, brightness=100, profile=16)[kind]
            if not (int(kind == "profile") <= int(value) <= limit):
                raise ValueError
        if kind == "clipzyPin" and not 1 <= int(value) <= 100:
            raise ValueError
        if kind == "posterStyle" and value not in ("next", "auto", "neon", "papier", "noc"):
            raise ValueError
        if kind == "url" and (
            urlsplit(value).scheme not in ("http", "https") or not urlsplit(value).hostname
        ):
            raise ValueError
        if kind == "spotify" and not value.startswith(
            ("spotify:playlist:", "https://open.spotify.com/playlist/")
        ):
            raise ValueError
        if kind == "path" and not Path(value).expanduser().is_absolute():
            raise ValueError
        if kind in ("app", "paste", "shortcut", "obsidian") and not value.strip():
            raise ValueError


def desktop(kind, value):
    if kind in companions.KINDS:
        return companions.run(kind, value)
    if kind in integrations.KINDS:
        return integrations.integration(kind, value)
    mac = sys.platform == "darwin"
    if kind == "url":
        if not webbrowser.open(value):
            raise OSError
        return
    if kind in ("obsidian", "spotify", "app", "path"):
        if kind == "obsidian":
            value = "obsidian://new?name=" + quote(value, safe="")
        if kind == "path":
            value = str(Path(value).expanduser())
        if mac:
            subprocess.run(
                ["open"] + (["-a", value] if kind == "app" else ["--", value]), check=True
            )
        else:
            os.startfile(value)
        return
    if kind == "volume":
        if mac:
            subprocess.run(
                ["osascript", "-e", f"set volume output volume {int(value)}"], check=True
            )
        else:
            from pycaw.pycaw import AudioUtilities

            AudioUtilities.GetSpeakers().EndpointVolume.SetMasterVolumeLevelScalar(
                int(value) / 100, None
            )
        return
    if kind == "brightness":
        return companions.brightness(int(value))
    if kind == "microphone":
        if mac:
            subprocess.run(
                [
                    "osascript",
                    "-e",
                    """if (input volume of (get volume settings)) > 0 then
set volume input volume 0
else
set volume input volume 50
end if""",
                ],
                check=True,
            )
        else:
            from pycaw.pycaw import AudioUtilities

            mic = AudioUtilities.GetMicrophone().EndpointVolume
            mic.SetMute(not mic.GetMute(), None)
        return
    if kind == "sleep":
        if mac:
            subprocess.run(["pmset", "sleepnow"], check=True)
        else:
            import ctypes

            if not ctypes.windll.powrprof.SetSuspendState(False, False, False):
                raise OSError
        return
    import pyautogui as ui

    mod = "command" if mac else "ctrl"
    if kind == "paste":
        import pyperclip

        pyperclip.copy(value)
        ui.hotkey(mod, "v")
    elif kind == "shortcut":
        keys = [k.strip().lower() for k in value.split("+")]
        if len(keys) > 6 or any(k not in ui.KEYBOARD_KEYS for k in keys):
            raise ValueError
        ui.hotkey(*keys)
    elif kind in ("leftDesk", "rightDesk"):
        ui.hotkey(
            *(["ctrl"] if mac else ["win", "ctrl"]), "left" if kind == "leftDesk" else "right"
        )
    elif kind in ("discordMute", "discordDeaf"):
        ui.hotkey(mod, "shift", "m" if kind == "discordMute" else "d")
    elif kind == "lock":
        ui.hotkey(*(["ctrl", "command", "q"] if mac else ["win", "l"]))
    elif kind == "screenshot":
        ui.hotkey(*(["command", "shift", "3"] if mac else ["win", "printscreen"]))
    else:
        raise ValueError


class Automation:
    def __init__(self, path, dispatch):
        self.path, self.dispatch = path, dispatch
        self.data = json.loads(path.read_text("utf8")) if path.exists() else {}
        self.cancel = threading.Event()
        self.thread = None
        self.failed = False
        self.toggles = set()

    def install(self, packs):
        if self.data.keys() & packs.keys():
            raise ValueError("Duplicate action ID")
        self.packs = packs
        self.check({**self.data, **packs})

    def check(self, data):
        if not isinstance(data, dict) or len(data) > 48:
            raise ValueError
        for key, entry in data.items():
            if not key.isalnum() or len(key) > 36 or not isinstance(entry, dict):
                raise ValueError
            if not isinstance(entry["name"], str) or not 1 <= len(entry["name"]) <= 40:
                raise ValueError
            for mode in ("tap", "hold", "off"):
                validate(entry[mode])

    def save(self, data):
        if data.keys() & self.packs.keys():
            raise ValueError
        self.check({**data, **self.packs})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), "utf8")
        tmp.replace(self.path)
        self.data = data
        self.toggles.clear()

    def catalog(self):
        return {
            key: dict(
                name=m["name"],
                active=key in self.toggles,
                confirm=any(
                    k in ("lock", "sleep") for mode in ("tap", "hold", "off") for k, v in m[mode]
                ),
            )
            for key, m in {**self.data, **self.packs}.items()
        }

    def busy(self):
        return bool(self.thread and self.thread.is_alive())

    def start(self, key, hold, confirmed):
        if (
            self.busy()
            or key not in self.catalog()
            or (self.catalog()[key]["confirm"] and not confirmed)
        ):
            raise ValueError
        entry = self.data.get(key) or self.packs[key]
        steps = entry["hold"] if hold else entry["off"] if key in self.toggles else entry["tap"]
        if not steps:
            raise ValueError
        self.cancel.clear()
        self.failed = False

        def run():
            try:
                for kind, value in steps:
                    if self.cancel.is_set():
                        return
                    if kind == "wait":
                        if self.cancel.wait(int(value)):
                            return
                    else:
                        self.dispatch(kind, value)
                if entry["off"] and not hold:
                    self.toggles.symmetric_difference_update([key])
            except Exception:
                self.failed = True

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()
