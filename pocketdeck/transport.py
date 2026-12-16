"""TLS configuration belongs to the computer and never travels in a layout."""

import json
import ssl
from pathlib import Path


def hostname(value):
    name = value.lower().encode("idna").decode() if value else ""
    if len(name) > 72 or not all(c.isalnum() or c in ".-" for c in name):
        raise ValueError("Invalid host name")
    return name


def context(cert, key):
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.minimum_version = ssl.TLSVersion.TLSv1_2
    server.load_cert_chain(cert, key, password=lambda: "")
    return server


def configure(folder, settings):
    cert = Path(settings["cert"]).expanduser()
    key = Path(settings["key"]).expanduser()
    if not all(p.is_absolute() and p.is_file() for p in (cert, key)):
        raise ValueError
    context(cert, key)
    data = dict(cert=str(cert), key=str(key), host=hostname(settings.get("host")))
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / "transport.tmp"
    tmp.write_text(json.dumps(data), "utf8")
    tmp.replace(folder / "transport.json")


def load(folder, cert=None, key=None, host=None, address=None):
    config = folder / "transport.json"
    if not cert and config.exists():
        data = json.loads(config.read_text("utf8"))
        if data.get("automatic"):
            from .autotls import prepare

            return prepare(folder, address)[0], ""
        cert, key = data["cert"], data["key"]
        host = host or data["host"]
    name = hostname(host)
    if not cert:
        cert, key = folder / "cert.pem", folder / "key.pem"
        if not cert.exists() and not key.exists():
            return None, name
    return context(cert, key), name
