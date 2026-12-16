import json
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path
from threading import RLock

from . import sharing, shell, transport
from .actions import execute
from .automation import Automation, desktop
from .devices import Devices, digest
from .gamepad import Gamepad
from .spotify import Player
from .widgets import Countdown, Metrics

ACTIONS = ("prev", "next", "timer", "reset", "down", "play", "up")
WIDGETS = (
    "cpu",
    "ram",
    "disk",
    "upload",
    "download",
    "temp",
    "battery",
    "clock",
    "downloadly",
    "appLoad",
)
ACTIONS += (
    ("countdown", "focus", "breakTime", "folder") + WIDGETS + ("macro", "track", "level", "mic")
)
ICONS = [
    "←",
    "→",
    "◷",
    "↺",
    "−",
    "▶",
    "+",
    "★",
    "◆",
    "●",
    "▤",
    "◫",
    "◈",
    "◉",
    "↑",
    "↓",
    "♨",
    "ϟ",
    "◷",
    "⇣",
    "◔",
    "▶",
    "♫",
    "◖",
    "◉",
]
COLORS = ["#ff2a3d", "#ab85ff", "#44cdb0", "#ffb04a", "#65adff"]


def tile(key):
    return dict(
        action=key,
        icon=ICONS[ACTIONS.index(key)],
        label="",
        color=COLORS[0],
        width=2 if key not in ("play", "down", "up") else (2 if key == "play" else 1),
    )


def initial():
    return dict(
        lang="en",
        profiles=[
            dict(name="", tiles=[tile(k) for k in ACTIONS[:4]]),
            dict(name="", tiles=[tile(k) for k in ACTIONS[4:7]]),
        ],
        selected=0,
    )


def bounded(n, low, high):
    return type(n) is int and low <= n <= high


def color(value):
    return isinstance(value, str) and bool(re.fullmatch(r"#[0-9a-fA-F]{6}", value))


def valid_tile(t, count):
    required = {"action", "label", "color", "icon", "width"}
    return (
        isinstance(t, dict)
        and required <= t.keys()
        and t.keys() - required <= {"endColor", "target", "minutes", "image", "macro"}
        and t["action"] in ACTIONS
        and isinstance(t["icon"], str)
        and len(t["icon"]) <= 12
        and isinstance(t.get("macro", ""), str)
        and len(t.get("macro", "")) <= 36
        and color(t["color"])
        and color(t.get("endColor", "#000000"))
        and isinstance(t["label"], str)
        and len(t["label"]) <= 30
        and bounded(t["width"], 1, 8)
        and bounded(t.get("target", 0), 0, count - 1)
        and bounded(t.get("minutes", 5), 1, 180)
        and isinstance(t.get("image", ""), str)
        and len(t.get("image", "")) <= 32768
        and re.fullmatch(r"(?:data:image/png;base64,[A-Za-z0-9+/=]+)?", t.get("image", ""))
        is not None
    )


def valid(config):
    if not isinstance(config, dict) or config.keys() != {
        "lang",
        "profiles",
        "selected",
    }:
        return False
    profiles = config["profiles"]
    if not (
        config["lang"] in ("en", "pl")
        and isinstance(profiles, list)
        and 2 <= len(profiles) <= 16
        and bounded(config["selected"], 0, len(profiles) - 1)
    ):
        return False
    for p in profiles:
        if not (
            isinstance(p, dict)
            and {"name", "tiles"} <= p.keys()
            and p.keys() - {"name", "tiles"} <= {"portrait", "landscape", "background", "apps"}
            and isinstance(p["name"], str)
            and len(p["name"]) <= 32
            and isinstance(p.get("apps", ""), str)
            and len(p.get("apps", "")) <= 256
            and color(p.get("background", "#101012"))
            and isinstance(p["tiles"], list)
            and len(p["tiles"]) <= 24
            and all(valid_tile(t, len(profiles)) for t in p["tiles"])
        ):
            return False
        for key in ("portrait", "landscape"):
            grid = p.get(key, [4, 3])
            if not (
                isinstance(grid, list) and len(grid) == 2 and all(bounded(n, 1, 8) for n in grid)
            ):
                return False
    return True


class Deck:
    def __init__(self, path, language=None, clock=time.monotonic, run=execute, shared=None):
        self.path = Path(path)
        self.clock, self.run = clock, run
        self.lock = RLock()
        self.config = initial()
        if self.path.exists():
            data = json.loads(self.path.read_text("utf8"))
            if not valid(data):
                raise ValueError("Invalid profile file")
            self.config = data
        self.revision = 0
        self.admin = secrets.token_urlsafe(32)
        self.secure = False
        self.tls_error = False
        self.devices = Devices(self.path.with_name("devices.json"))
        self.pair_reset(not self.devices.entries)
        self.started = None
        self.elapsed = 0
        self.countdown = Countdown()
        self.metrics = Metrics()
        self.automation = Automation(self.path.with_name("actions.json"), self.dispatch)
        self.automation.install(sharing.extensions(self.path.parent / "extensions"))
        self.shared = sharing.SharedLayouts(shared) if shared else None
        self.next_sync = 0
        if self.shared:
            self.shared.pull(self)
        self.closed = False
        self.pinned = True
        self.pointer_ids = set()
        self.gamepad = Gamepad()
        self.spotify = Player(self.path.parent)
        self.track = {}
        self.audio = {}
        if language:
            self.save(dict(self.config, lang=language))

    def dispatch(self, kind, value):
        if kind in ("spotifyPlay", "spotifyPause") or (
            kind == "spotify" and (self.spotify.client or self.spotify.fallback)
        ):
            self.spotify.run(kind, value)
        elif kind in ("play", "up", "down"):
            self.run(kind)
        elif kind in ("profile", "focus", "timer"):
            with self.lock:
                if self.automation.cancel.is_set():
                    return
                if kind == "profile":
                    self.save(dict(self.config, selected=int(value) - 1))
                elif kind == "focus":
                    self.countdown.clear()
                    self.countdown.toggle(self.clock(), "focus", 25)
                else:
                    self.started, self.elapsed = self.clock(), 0
        else:
            desktop(kind, value)

    def pair_reset(self, offer=True):
        self.invite = secrets.token_urlsafe(24) if offer else ""
        self.expires = self.clock() + 120
        self.pending = self.code = ""

    def save(self, data, publish=True):
        if not valid(data):
            raise ValueError
        if len(json.dumps(data, ensure_ascii=False).encode()) > 2097000:
            raise ValueError
        if publish and self.shared and data["profiles"] != self.config["profiles"]:
            self.shared.publish(data["profiles"])
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), "utf8")
        tmp.replace(self.path)
        self.config = data
        self.revision += 1

    def request(self, token, body, local=False, *, stream=None):
        with self.lock:
            now = self.clock()
            op = body["op"]
            admin = local and token == self.admin
            if self.closed:
                raise PermissionError
            if self.invite and now >= self.expires:
                self.pair_reset()
            if (
                op == "join"
                and len(self.devices.entries) < 16
                and self.invite
                and not self.pending
                and token == self.invite
            ):
                self.pending = secrets.token_urlsafe(32)
                self.code = f"{secrets.randbelow(1000000):06d}"
                return dict(key=self.pending, code=self.code)
            if token and token == self.pending and op == "state":
                return dict(wait=True, code=self.code, lang=self.config["lang"])
            phone = self.devices.entries.get(digest(token)) if token else None
            if phone and phone["remember"] and not self.secure:
                raise PermissionError
            if not admin and not phone:
                raise PermissionError
            if self.shared and now >= self.next_sync:
                self.next_sync = now + 2
                self.shared.pull(self)
            if phone:
                phone["seen"] = now
            if op == "state":
                pass
            elif admin and op == "approve" and self.pending and body["code"] == self.code:
                self.devices.add(
                    self.pending,
                    body.get("role", "control"),
                    self.secure and body.get("remember") is True,
                )
                self.pair_reset(False)
            elif admin and op == "invite" and len(self.devices.entries) >= 16:
                raise ValueError
            elif admin and op in ("invite", "reject"):
                self.pair_reset(op == "invite" or not self.devices.entries)
            elif admin and op == "gamepad" and self.secure:
                owner = body["device"]
                if not any(
                    d["id"] == owner and d["role"] != "view" for d in self.devices.entries.values()
                ):
                    raise ValueError
                mode = body["mode"]
                if mode == "off":
                    if self.gamepad.owner == owner:
                        self.gamepad.close()
                else:
                    try:
                        self.gamepad.assign(owner, body["layout"], mode)
                    except Exception:
                        error = {"keys": "padKeysError", "dsu": "padPortError"}.get(
                            mode,
                            "padDriverError" if sys.platform == "win32" else "padHidError",
                        )
                        return dict(error=error, seq=0)
            elif phone and phone["role"] != "view" and self.secure and op == "gamepadInput":
                self.gamepad.input(phone["id"], body["data"]["frame"], stream)
                return {}
            elif admin and op == "pointer" and self.secure:
                device = body["device"]
                if not any(
                    d["id"] == device and d["role"] != "view" for d in self.devices.entries.values()
                ):
                    raise ValueError
                self.pointer_ids.symmetric_difference_update([device])
            elif phone and op == "pointerInput" and self.secure and phone["id"] in self.pointer_ids:
                from .live import pointer

                pointer(body["data"])
                return {}
            elif admin and op == "pin":
                self.pinned = body["enabled"] is True
            elif admin and op == "spotifyConnect":
                self.spotify.connect(body["client"])
            elif admin and op == "spotifyDisconnect":
                self.spotify.disconnect()
                self.track = {}
            elif admin and op == "autoTls":
                from . import autotls

                if not getattr(self, "auto_address", None):
                    return dict(error="noTlsAddress")
                try:
                    return autotls.enable(self.path.parent, self.auto_address)
                except (ValueError, OSError, TypeError):
                    return dict(error="invalidTls")
            elif admin and op == "transport":
                try:
                    transport.configure(self.path.parent, body)
                except (ValueError, OSError, TypeError, KeyError):
                    return dict(error="invalidTls")
            elif admin and op == "login":
                shell.login(body["enabled"] is True)
            elif admin and op == "macros" and body["rev"] == self.revision:
                if self.automation.busy():
                    raise ValueError
                self.automation.save(body["data"])
                self.revision += 1
            elif (admin or phone and phone["role"] != "view") and op == "cancel":
                self.automation.cancel.set()
            elif admin and op == "disconnect":
                self.automation.cancel.set()
                self.devices.remove(body.get("device"))
                if not body.get("device") or self.gamepad.owner == body["device"]:
                    self.gamepad.close()
                self.pointer_ids.intersection_update(d["id"] for d in self.devices.entries.values())
                self.pair_reset(not self.devices.entries)
            elif admin and op == "quit":
                self.automation.cancel.set()
                self.gamepad.close()
                self.closed = True
                self.pair_reset()
            elif (
                (admin or phone and phone["role"] == "edit")
                and op == "save"
                and body["rev"] == self.revision
            ):
                self.save(body["config"])
            elif phone and phone["role"] != "view" and op in ("tap", "select"):
                if (
                    body["rev"] != self.revision
                    or body["seq"] != phone["seq"] + 1
                    or type(body["index"]) is not int
                    or body["index"] < 0
                ):
                    raise ValueError
                i = body["index"]
                phone["seq"] += 1
                if op == "select":
                    self.save(dict(self.config, selected=i))
                else:
                    item = self.config["profiles"][self.config["selected"]]["tiles"][i]
                    key = item["action"]
                    if key in ("level", "mic"):
                        if key == "level" and not bounded(body.get("value"), 0, 100):
                            raise ValueError
                        if key == "mic" and not self.secure:
                            return dict(error="tlsRequired", seq=phone["seq"])
                        try:
                            desktop(
                                "volume" if key == "level" else "microphone",
                                str(body.get("value", 0)),
                            )
                        except Exception:
                            return dict(error="blocked", seq=phone["seq"])
                    elif key == "macro":
                        if not self.secure:
                            return dict(error="tlsRequired", seq=phone["seq"])
                        self.automation.start(
                            item.get("macro", ""),
                            body.get("hold") is True,
                            body.get("confirmed") is True,
                        )
                    elif key == "folder":
                        self.save(dict(self.config, selected=item.get("target", 0)))
                    elif key in WIDGETS or key == "track":
                        pass
                    elif key in ("countdown", "focus", "breakTime"):
                        self.countdown.toggle(
                            now,
                            key,
                            25
                            if key == "focus"
                            else 5
                            if key == "breakTime"
                            else item.get("minutes", 5),
                        )
                    elif key == "reset":
                        self.countdown.clear()
                        self.started, self.elapsed = None, 0
                    elif key == "timer":
                        if self.started is None:
                            self.started = now
                        else:
                            self.elapsed += now - self.started
                            self.started = None
                    else:
                        try:
                            self.run(key)
                        except (OSError, subprocess.SubprocessError):
                            return dict(error="blocked", seq=phone["seq"])
            else:
                raise PermissionError
            seconds = self.elapsed + (now - self.started if self.started is not None else 0)
            state = dict(
                audio=self.audio,
                track=self.track,
                catalog=self.automation.catalog(),
                working=self.automation.busy(),
                failed=self.automation.failed,
                config=self.config,
                rev=self.revision,
                seq=phone["seq"] if phone else 0,
                role=phone["role"] if phone else "admin",
                gamepad=self.gamepad.info if phone and self.gamepad.owner == phone["id"] else None,
                pointer=bool(phone and phone["id"] in self.pointer_ids),
                remembered=bool(phone and phone["remember"]),
                countdown=self.countdown.read(now),
                metrics=self.metrics.read(
                    self.config["profiles"][self.config["selected"]]["tiles"]
                ),
                seconds=int(seconds),
                running=self.started is not None,
            )
            if admin:
                devices = self.devices.list(now)
                for device in devices:
                    device["gamepad"] = (
                        self.gamepad.info if device["id"] == self.gamepad.owner else None
                    )
                    device["pointer"] = device["id"] in self.pointer_ids
                state.update(
                    syncError=bool(self.shared and self.shared.error),
                    pinned=self.pinned,
                    login=shell.login_path().exists(),
                    macros=self.automation.data,
                    invite=self.invite,
                    code=self.code,
                    devices=devices,
                    secure=self.secure,
                    windows=sys.platform == "win32",
                    tlsError=self.tls_error,
                    spotifyStatus=self.spotify.status,
                    paired=bool(devices),
                    online=any(d["online"] for d in devices),
                    ttl=max(0, int(self.expires - now)),
                )
            if op == "state" and body.get("known") == self.revision:
                state.pop("config")
                state.pop("macros", None)
                state["unchanged"] = True
            return state
