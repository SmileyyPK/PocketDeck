import socket
import struct
import tempfile
import time
import unittest
import zlib
from pathlib import Path
from unittest.mock import Mock, patch

from pocketdeck import dsu, gamepad
from pocketdeck.core import Deck


class GamepadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.deck = Deck(Path(tmp.name) / "profiles.json", run=lambda _: None)
        self.addCleanup(self.deck.gamepad.close)
        for token, role in [("first", "control"), ("second", "edit"), ("viewer", "view")]:
            self.deck.devices.add(token, role, False)
        self.owner, self.other, self.viewer = [d["id"] for d in self.deck.devices.entries.values()]
        self.socket = object()
        self.frame = [1, 100, -50, 0, 0, 42, 255]

    def assign(self, device):
        return self.deck.request(
            self.deck.admin, dict(op="gamepad", layout="ps", device=device, mode="native"), True
        )

    def send(self, key, frame, stream):
        return self.deck.request(
            key, dict(op="gamepadInput", data=dict(frame=frame)), stream=stream
        )

    @patch("pocketdeck.gamepad.output")
    def test_explicit_assignment_requires_tls_and_live_stream(self, output):
        with self.assertRaises(PermissionError):
            self.assign(self.owner)
        self.deck.secure = True
        with self.assertRaises(ValueError):
            self.assign(self.viewer)
        self.assign(self.owner)
        output.assert_called_once_with("ps", "native")
        for token, stream in [("first", None), ("second", self.socket), ("viewer", self.socket)]:
            with self.assertRaises(PermissionError):
                self.send(token, self.frame, stream)
        for frame in [
            [],
            [True] * 7,
            [16384, 0, 0, 0, 0, 0, 0],
            [1, 101, 0, 0, 0, 0, 0],
            [0] * 6 + [256],
        ]:
            with self.assertRaises(ValueError):
                self.send("first", frame, self.socket)
        self.send("first", self.frame, self.socket)
        output.return_value.write.assert_called_with(self.frame)
        self.deck.gamepad.release(object())
        output.return_value.write.assert_called_with(self.frame)
        self.deck.gamepad.release(self.socket)
        output.return_value.write.assert_called_with(gamepad.NEUTRAL)
        self.assign(self.other)
        with self.assertRaises(PermissionError):
            self.send("first", self.frame, self.socket)
        self.send("second", self.frame, self.socket)
        self.deck.request(self.deck.admin, dict(op="disconnect", device=self.other), True)
        output.return_value.write.assert_called_with(gamepad.NEUTRAL)
        self.assertIsNone(self.deck.gamepad.owner)

    @patch("pocketdeck.gamepad.output")
    def test_timeout_and_failed_device(self, output):
        self.deck.secure = True
        self.assign(self.owner)
        self.send("first", self.frame, self.socket)
        for _ in range(50):
            if self.deck.gamepad.source is None:
                break
            time.sleep(0.025)
        output.return_value.write.assert_called_with(gamepad.NEUTRAL)
        output.side_effect = OSError()
        self.assertIn("error", self.assign(self.owner))
        self.assertIsNone(self.deck.gamepad.owner)

    def test_hid_and_windows(self):
        self.assertEqual(
            gamepad.hid_report(gamepad.NEUTRAL), bytes([0, 0, 8, 128, 128, 128, 128, 0, 0])
        )
        frame = [1 | (1 << 10) | (1 << 11), 100, -100, 0, 0, 0, 255]
        self.assertEqual(gamepad.hid_report(frame), bytes([1, 0, 1, 255, 1, 128, 128, 0, 255]))
        for ps, buttons in [(True, 0x821), (False, 0x1009)]:
            pad = gamepad.WindowsPad.__new__(gamepad.WindowsPad)
            pad.ps = ps
            pad.pad = Mock()
            pad.write(frame)
            self.assertEqual(pad.pad.report.wButtons, buttons)
            pad.pad.left_joystick_float.assert_called_once_with(1, -1 if ps else 1)
            pad.pad.right_trigger.assert_called_once_with(255)
            pad.pad.update.assert_called_once()

    def test_dsu_loopback(self):
        pad = dsu.DSUPad(0)
        self.addCleanup(pad.close)
        pad.write(self.frame)
        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(client.close)
        client.settimeout(1)

        def request(kind, body):
            msg = bytearray(
                struct.pack("<4sHHIII", b"DSUC", 1001, len(body) + 4, 0, 100, kind) + body
            )
            struct.pack_into("<I", msg, 8, zlib.crc32(msg))
            client.sendto(msg, pad.sock.getsockname())
            reply = client.recv(128)
            self.assertEqual(reply[:4], b"DSUS")
            self.assertEqual(
                struct.unpack_from("<I", reply, 8)[0], zlib.crc32(reply[:8] + bytes(4) + reply[12:])
            )
            return reply[20:]

        self.assertEqual(request(dsu.VERSION, b""), struct.pack("<H", 1001))
        self.assertEqual(request(dsu.PORTS, struct.pack("<IB", 1, 0)), dsu.DEVICE + b"\0")
        data = request(dsu.DATA, bytes(8))
        self.assertEqual(len(data), 80)
        self.assertEqual(data[17], 35)
        self.assertEqual(data[20:24], bytes([255, 192, 128, 128]))
        self.assertEqual(data[34:36], bytes([255, 42]))

    def test_keyboard_releases_only_held_keys(self):
        with patch.dict("sys.modules", pyautogui=Mock()):
            keys = gamepad.Keys()
            keys.write(self.frame)
            self.assertEqual(keys.held, {"space", "d", "w", "z", "x"})
            keys.write(self.frame)
            self.assertEqual(keys.ui.keyDown.call_count, 5)
            keys.close()
            self.assertEqual(keys.ui.keyUp.call_count, 5)
