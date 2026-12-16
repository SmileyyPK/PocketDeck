"""Small fixed-command mailbox shared by development builds. No network listener."""

import json
import os
import time
from pathlib import Path


class Mailbox:
    def __init__(self, app, folder=None):
        self.base = folder or Path.home() / ".pocketdeck" / "bridge"
        self.app = app
        self.last = 0

    def poll(self, dispatch, status):
        now = time.monotonic()
        if now - self.last < 0.25 or not self.base.is_dir():
            return
        self.last = now
        try:
            request = self.base / (self.app + ".request")
            if request.is_file():
                raw = request.read_text("utf8")
                request.unlink(missing_ok=True)
                data = json.loads(raw)
                if 0 <= time.time() - data["time"] < 5:
                    dispatch(data["op"])
            path = self.base / (self.app + ".json")
            tmp = path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(json.dumps(dict(time=time.time(), **status())), encoding="utf8")
            tmp.replace(path)
        except (OSError, ValueError, KeyError, TypeError):
            return
