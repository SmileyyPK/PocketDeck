"""Approved local actions. No clipboard contents or download names travel to the panel."""

import ctypes
import json
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

KINDS = (
    "clipzy",
    "clipzyPin",
    "fastqr",
    "translateit",
    "usefulbar",
    "sweepit",
    "downloadPause",
    "downloadResume",
    "posterStyle",
)


def brightness(percent):
    if not 0 <= percent <= 100:
        raise ValueError
    if sys.platform == "darwin":
        graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        graphics.CGMainDisplayID.restype = ctypes.c_uint32
        display = graphics.CGMainDisplayID()
        service = ctypes.CDLL(
            "/System/Library/PrivateFrameworks/DisplayServices.framework/DisplayServices"
        )
        setter = service.DisplayServicesSetBrightness
        setter.argtypes = [ctypes.c_uint32, ctypes.c_float]
        setter.restype = ctypes.c_int
        if not display or setter(display, percent / 100) != 0:
            raise OSError("Brightness unavailable")
    else:
        import screen_brightness_control as sbc

        sbc.set_brightness(percent)


def mailbox():
    return Path.home() / ".pocketdeck" / "bridge"


def status(app):
    try:
        data = json.loads((mailbox() / (app + ".json")).read_text("utf8"))
        if 0 <= time.time() - data["time"] < 3:
            return data
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return {}


def send(app, op):
    folder = mailbox()
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / (app + ".request")
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(time=time.time(), op=op)), encoding="utf8")
    tmp.replace(file)
    for _ in range(25):
        if not file.exists():
            return
        time.sleep(0.05)
    file.unlink(missing_ok=True)
    raise OSError("Start the companion build")


def pin(position):
    if not 1 <= position <= 100:
        raise ValueError
    path = Path.home() / ".clipzy" / "history.db"
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        item = db.execute(
            "SELECT text FROM items WHERE pinned=1 AND kind='text' ORDER BY last_used DESC,id DESC LIMIT 1 OFFSET ?",
            (position - 1,),
        ).fetchone()
    if not item:
        raise ValueError
    return item[0]


def run(kind, value):
    from .automation import desktop
    from .integrations import hub_entry

    if kind == "clipzyPin":
        return desktop("paste", pin(int(value)))
    if kind == "sweepit":
        app = Path(hub_entry("sweepit"))
        if app.suffix == ".app":
            app = app / "Contents" / "MacOS" / app.stem
        folder = Path(value).expanduser() if value else Path.home() / "Downloads"
        if not folder.is_absolute() or not folder.is_dir():
            raise ValueError
        subprocess.run([str(app), "--dry-run", str(folder)], check=True, timeout=120)
        return
    if kind in ("downloadPause", "downloadResume"):
        return send("downloadly", "pause" if kind == "downloadPause" else "resume")
    if kind == "posterStyle":
        if value not in ("auto", "noc", "papier", "neon", "next"):
            raise ValueError
        return send("seethemusic", value)
    mod = "command" if sys.platform == "darwin" else "alt"
    keys = {
        "clipzy": f"ctrl+{mod}+v",
        "fastqr": "ctrl+alt+q",
        "translateit": f"ctrl+{mod}+t",
        "usefulbar": "alt+space",
    }
    return desktop("shortcut", keys[kind])
