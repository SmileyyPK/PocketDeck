"""Only digests of explicitly remembered HTTPS devices go to disk."""

import hashlib
import json
import secrets


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


class Devices:
    def __init__(self, path):
        self.path = path
        self.entries = {}
        if path.exists():
            for token, item in json.loads(path.read_text("utf8")).items():
                self.entries[token] = dict(item, seen=None, seq=0)

    def save(self):
        data = {
            k: dict(id=v["id"], role=v["role"], remember=True)
            for k, v in self.entries.items()
            if v["remember"]
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), "utf8")
        tmp.replace(self.path)

    def add(self, key, role, remember):
        if role not in ("view", "control", "edit") or len(self.entries) >= 16:
            raise ValueError
        self.entries[digest(key)] = dict(
            id=secrets.token_hex(4), role=role, remember=remember, seen=None, seq=0
        )
        if remember:
            self.save()

    def remove(self, device=None):
        self.entries = {k: v for k, v in self.entries.items() if device and v["id"] != device}
        self.save()

    def list(self, now):
        return [
            dict(
                id=d["id"],
                role=d["role"],
                remember=d["remember"],
                online=d["seen"] is not None and now - d["seen"] < 5,
            )
            for d in self.entries.values()
        ]
