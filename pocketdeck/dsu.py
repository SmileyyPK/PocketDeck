"""Loopback-only DSU server for emulators. https://v1993.github.io/cemuhook-protocol/"""

import secrets
import socket
import struct
import threading
import time
import zlib

VERSION, PORTS, DATA = range(0x100000, 0x100003)
ADDRESS = b"\x02PD\x00\x00\x01"
DEVICE = bytes([0, 2, 2, 1]) + ADDRESS + bytes([5])


def payload(frame, seq):
    mask, x, y, u, v, lt, rt = frame

    def bits(indices):
        return sum(((mask >> i) & 1) << n for n, i in enumerate(indices))

    controls = bits([6, 8, 9, 7, 10, 11, 12, 13])
    actions = (bits([4, 5, 2, 0, 1, 3]) << 2) | ((rt > 0) << 1) | (lt > 0)
    axes = bytes(128 + round(a * 1.27) for a in [x, -y, u, -v])
    analog = bytes(255 * ((mask >> i) & 1) for i in [13, 12, 11, 10, 3, 1, 0, 2, 5, 4])
    return (
        DEVICE
        + struct.pack("<BIBBxx", 1, seq, controls, actions)
        + axes
        + analog
        + bytes([rt, lt])
        + bytes(12)
        + struct.pack("<Q", time.monotonic_ns() // 1000)
        + bytes(24)
    )


class DSUPad:
    def __init__(self, port=26760):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.bind(("127.0.0.1", port))
        except OSError:
            self.sock.close()
            raise
        self.id = secrets.randbits(32)
        self.frame = (0,) * 7
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._serve, daemon=True)
        self.thread.start()

    def write(self, frame):
        self.frame = tuple(frame)

    def close(self):
        self.stop.set()
        self.thread.join(0.2)
        self.sock.close()

    def _send(self, addr, kind, data):
        packet = bytearray(
            struct.pack("<4sHHIII", b"DSUS", 1001, len(data) + 4, 0, self.id, kind) + data
        )
        struct.pack_into("<I", packet, 8, zlib.crc32(packet))
        try:
            self.sock.sendto(packet, addr)
        except OSError:
            pass

    def _serve(self):
        clients = {}
        seq = 0
        tick = time.monotonic()
        while True:
            self.sock.settimeout(max(0.001, tick - time.monotonic()))
            try:
                data, addr = self.sock.recvfrom(128)
                self._request(data, addr, clients)
            except OSError:
                pass
            now = time.monotonic()
            if now >= tick or self.stop.is_set():
                tick = now + 1 / 60
                seq = (seq + 1) & 0xFFFFFFFF
                for addr, end in list(clients.items()):
                    if end <= now:
                        del clients[addr]
                    else:
                        self._send(addr, DATA, payload(self.frame, seq))
                if self.stop.is_set():
                    return

    def _request(self, data, addr, clients):
        if len(data) < 20 or data[:4] != b"DSUC":
            return
        version, size, crc, _, kind = struct.unpack_from("<HHIII", data, 4)
        if (
            version != 1001
            or size != len(data) - 16
            or crc != zlib.crc32(data[:8] + bytes(4) + data[12:])
        ):
            return
        body = data[20:]
        if kind == VERSION:
            self._send(addr, kind, struct.pack("<H", 1001))
        elif kind == PORTS and len(body) >= 4:
            count = struct.unpack_from("<I", body)[0]
            if count <= 4:
                for port in body[4 : 4 + count]:
                    if port < 4:
                        self._send(
                            addr,
                            kind,
                            DEVICE + b"\0" if port == 0 else bytes([port]) + bytes(11),
                        )
        elif kind == DATA and len(body) == 8:
            flags, slot = body[:2]
            if flags & 1 and slot or flags & 2 and body[2:] != ADDRESS:
                return
            if len(clients) < 8 or addr in clients:
                clients[addr] = time.monotonic() + 5
