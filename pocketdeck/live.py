"""WebSocket invalidations and opt-in presentation pointer."""

import json
import time


def pointer(data):
    import pyautogui as ui

    kind = data["kind"]
    if kind == "move":
        x, y = data["x"], data["y"]
        if type(x) is int and type(y) is int and max(abs(x), abs(y)) <= 400:
            ui.moveRel(x, y, _pause=False)
    elif kind == "scroll":
        if type(data["y"]) is int and abs(data["y"]) <= 10:
            ui.scroll(data["y"], _pause=False)
    elif kind in ("left", "right"):
        ui.click(button=kind)
    elif kind == "text" and isinstance(data["value"], str) and len(data["value"]) <= 500:
        from .automation import desktop

        desktop("paste", data["value"])
    elif kind in ("enter", "backspace", "space"):
        ui.press(kind)


def stream(handler):
    from wsproto import ConnectionType, WSConnection
    from wsproto.events import (
        AcceptConnection,
        CloseConnection,
        Ping,
        Request,
        TextMessage,
    )
    from wsproto.utilities import ProtocolError

    server = handler.server
    deck = server.deck
    sock = handler.connection
    ws = WSConnection(ConnectionType.SERVER)
    handler.close_connection = True
    try:
        ws.initiate_upgrade_connection(
            [(k.encode(), v.encode()) for k, v in handler.headers.items()], handler.path
        )
        if not any(isinstance(ev, Request) for ev in ws.events()):
            return
        sock.sendall(ws.send(AcceptConnection()))
        key = ""
        previous = None
        last = time.monotonic()
        sock.settimeout(0.15)
        while not deck.closed:
            try:
                raw = sock.recv(4096)
                if not raw:
                    return
                ws.receive_data(raw)
            except TimeoutError:
                pass
            for event in ws.events():
                if isinstance(event, CloseConnection):
                    sock.sendall(ws.send(event.response()))
                    return
                if isinstance(event, Ping):
                    sock.sendall(ws.send(event.response()))
                if isinstance(event, TextMessage):
                    if not event.message_finished or len(event.data) > 2048:
                        return
                    if not key:
                        key = event.data
                    else:
                        data = json.loads(event.data)
                        if not isinstance(data, dict):
                            return
                        op = "gamepadInput" if data.get("kind") == "gamepad" else "pointerInput"
                        deck.request(key, dict(op=op, data=data), server.local, stream=sock)
            now = time.monotonic()
            if not key:
                if now - last > 5:
                    return
                continue
            with deck.lock:
                signature = (
                    deck.revision,
                    deck.started,
                    deck.elapsed,
                    deck.countdown.end,
                    deck.countdown.mode,
                    deck.code,
                    deck.invite,
                    deck.automation.busy(),
                    tuple(deck.devices.entries),
                    tuple(sorted(deck.pointer_ids)),
                    deck.gamepad.owner,
                    deck.gamepad.info,
                )
            if signature != previous or now - last >= 1:
                result = deck.request(key, dict(op="state"), server.local)
                if result.get("wait"):
                    return
                sock.sendall(ws.send(TextMessage(data="refresh")))
                previous, last = signature, now
    except (OSError, ValueError, TypeError, KeyError, ProtocolError, ImportError):
        return
    finally:
        deck.gamepad.release(sock)
