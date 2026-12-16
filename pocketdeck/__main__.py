import argparse
import ipaddress
import json
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import audio, integrations, shell, transport
from .core import Deck

WEB = Path(__file__).parent / "web"


def addresses():
    values = []
    for host in (socket.gethostname(), "localhost"):
        try:
            values.extend(socket.gethostbyname_ex(host)[2])
        except OSError:
            pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))
            values.insert(0, probe.getsockname()[0])
    except OSError:
        pass
    return list(dict.fromkeys(a for a in values if private(a)))


def private(a):
    addr = ipaddress.ip_address(a)
    return any(
        addr in ipaddress.ip_network(n) for n in ("10.0.0.0/8", "192.168.0.0/16", "172.16.0.0/12")
    )


class PanelServer(ThreadingHTTPServer):
    request_queue_size = 32

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(12)
        return connection, address


class Handler(BaseHTTPRequestHandler):

    def log_message(self, *_):
        pass

    def send(self, code, payload, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.send(403, b"{}")
        name = self.path.split("?")[0]
        if name == "/live":
            if (
                self.headers.get("Origin") != self.server.scheme + "://" + self.server.host
                or self.headers.get("Upgrade", "").lower() != "websocket"
            ):
                return self.send(403, b"{}")
            try:
                from .live import stream

                return stream(self)
            except ImportError:
                return self.send(503, b"{}")
        if name == "/":
            name = "/index.html"
        path = (WEB / name[1:]).resolve()
        if path.is_file() and WEB.resolve() in path.parents:
            return self.send(
                200,
                path.read_bytes(),
                {
                    ".html": "text/html; charset=utf-8",
                    ".css": "text/css; charset=utf-8",
                    ".js": "text/javascript; charset=utf-8",
                    ".webmanifest": "application/manifest+json",
                    ".svg": "image/svg+xml",
                    ".png": "image/png",
                    ".ttf": "font/ttf",
                    ".txt": "text/plain; charset=utf-8",
                }.get(path.suffix, "application/octet-stream"),
            )
        self.send(404, b"{}")

    def do_POST(self):
        origin = getattr(self.server, "scheme", "http") + "://" + self.server.host
        if (
            self.path != "/api"
            or self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != origin
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send(403, b"{}")
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 2097152:
                raise ValueError
            body = json.loads(self.rfile.read(length))
            result = self.server.deck.request(
                self.headers.get("X-Deck", ""), body, self.server.local
            )
            if self.server.local:
                result["url"] = self.server.url
            self.send(200, json.dumps(result).encode())
        except PermissionError:
            self.send(403, b"{}")
        except (ValueError, TypeError, LookupError, AttributeError, RecursionError):
            self.send(400, b"{}")
        except OSError:
            self.send(500, b"{}")


def serve(address, deck, local, context=None, port=0, hostname=None):
    server = PanelServer((address, port), Handler)
    server.scheme = "https" if context else "http"
    if context:
        # Browsers preconnect several sockets. Negotiate TLS in the request thread on first read.
        server.socket = context.wrap_socket(
            server.socket, server_side=True, do_handshake_on_connect=False
        )
    server.host = "%s:%d" % server.server_address
    if hostname:
        server.host = "%s:%d" % (hostname, server.server_address[1])
    server.deck, server.local = deck, local
    server.url = ""
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser()
    from . import __version__

    parser.add_argument("--version", action="version", version="PocketDeck " + __version__)
    parser.add_argument("--language", choices=("en", "pl"))
    parser.add_argument("--background", action="store_true")
    parser.add_argument("--settings", action="store_true")
    parser.add_argument("--ip")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--hostname")
    parser.add_argument("--cert")
    parser.add_argument("--key")
    parser.add_argument("--sync-folder", default=os.getenv("POCKETDECK_SYNC_FOLDER"))
    parser.add_argument("--port", type=int, default=8791)
    args = parser.parse_args()
    if bool(args.cert) != bool(args.key):
        parser.error("Supply both --cert and --key")
    if args.self_test:
        for name in [
            "index.html",
            "app.js",
            "style.css",
            "live.js",
            "gamepad.js",
            "studio.js",
            "automation.js",
            "manifest.webmanifest",
            "sw.js",
            "icon.png",
            "qr.js",
            "icon.svg",
            "fonts/SpaceGrotesk-Regular.ttf",
        ]:
            assert (WEB / name).stat().st_size > 0
        assert Deck(WEB / "missing.json").config["lang"] == "en"
        from tempfile import TemporaryDirectory
        from .autotls import prepare

        with TemporaryDirectory() as tmp:
            prepare(Path(tmp), "192.168.1.1")
        from .spotify import manager

        assert manager("0" * 32).redirect_uri.startswith("http://127.0.0.1:")
        return
    deck = Deck(
        Path.home() / ".pocketdeck" / "profiles.json", args.language, shared=args.sync_folder
    )
    threading.Thread(target=audio.watch, args=(deck,), daemon=True).start()
    threading.Thread(target=integrations.watch_music, args=(deck,), daemon=True).start()
    local = serve("127.0.0.1", deck, True)
    remote = None
    deck.auto_address = None
    for ip in [args.ip] if args.ip else addresses():
        if not private(ip):
            continue
        if not (args.cert or args.key or args.hostname):
            deck.auto_address = ip
        try:
            context, host = transport.load(
                deck.path.parent, args.cert, args.key, args.hostname, ip
            )
            deck.secure = context is not None
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            deck.tls_error = True
            break
        try:
            remote = serve(ip, deck, False, context, args.port, host)
            local.url = remote.scheme + "://" + remote.host
            break
        except OSError:
            continue
    url = (
        "http://" + local.host + "/#admin=" + deck.admin + ("&settings=1" if args.settings else "")
    )
    try:
        shell.run(deck, url, args.background)
    finally:
        deck.gamepad.close()
        for server in (remote, local):
            if server:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    main()
