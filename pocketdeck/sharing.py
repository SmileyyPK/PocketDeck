"""Portable layouts and declarative extensions, without executable plug-ins."""

import hashlib
import json
import os
import tempfile
from pathlib import Path


def extensions(folder):
    result = {}
    for path in sorted(folder.glob("*.json")):
        if path.stat().st_size > 2097152:
            raise ValueError("Extension too large")
        pack = json.loads(path.read_text("utf8"))
        if pack.get("version") != 1 or not isinstance(pack.get("actions"), dict):
            raise ValueError("Expected PocketDeck action extension v1")
        for key, value in pack["actions"].items():
            if key in result:
                raise ValueError("Duplicate extension ID")
            result[key] = value
    return result


class SharedLayouts:
    def __init__(self, folder):
        self.path = Path(folder).expanduser() / "PocketDeck.layouts.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.last = None
        self.error = False

    def snapshot(self):
        if not self.path.exists():
            return None, None
        if self.path.stat().st_size > 2097152:
            raise ValueError
        raw = self.path.read_bytes()
        return hashlib.sha256(raw).digest(), raw

    def pull(self, deck):
        try:
            stamp, raw = self.snapshot()
            if stamp is None and self.last is None:
                self.publish(deck.config["profiles"])
            elif stamp is not None and stamp != self.last:
                profiles = json.loads(raw)
                deck.save(
                    dict(
                        deck.config,
                        profiles=profiles,
                        selected=min(deck.config["selected"], len(profiles) - 1),
                    ),
                    publish=False,
                )
                self.last = stamp
            self.error = False
        except (ValueError, TypeError, OSError, RecursionError):
            self.error = True

    def publish(self, profiles):
        stamp, _ = self.snapshot()
        if stamp != self.last:
            raise ValueError("Layout changed on another computer")
        raw = json.dumps(profiles, ensure_ascii=False).encode()
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as file:
            file.write(raw)
        try:
            os.replace(file.name, self.path)
        finally:
            Path(file.name).unlink(missing_ok=True)
        self.last = hashlib.sha256(raw).digest()
