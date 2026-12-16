"""One explicitly assigned phone, full-state reports and a local dead-man timeout."""

import ctypes as c
import plistlib
import struct
import sys
import threading
import time
from contextlib import suppress

BUTTONS = [
    "a",
    "b",
    "x",
    "y",
    "lb",
    "rb",
    "back",
    "start",
    "ls",
    "rs",
    "up",
    "right",
    "down",
    "left",
]
NEUTRAL = (0, 0, 0, 0, 0, 0, 0)


def hat(mask):
    up, right, down, left = (int(bool(mask & (1 << i))) for i in range(10, 14))
    return {
        (0, -1): 0,
        (1, -1): 1,
        (1, 0): 2,
        (1, 1): 3,
        (0, 1): 4,
        (-1, 1): 5,
        (-1, 0): 6,
        (-1, -1): 7,
    }.get((right - left, down - up), 8)


class WindowsPad:
    def __init__(self, layout):
        import vgamepad as vg

        self.ps = layout == "ps"
        self.pad = vg.VDS4Gamepad() if self.ps else vg.VX360Gamepad()

    def write(self, frame):
        mask, x, y, u, v, lt, rt = frame
        p = self.pad
        p.reset()
        # Screen coordinates grow downwards. XInput uses positive Y for up.
        sign = 1 if self.ps else -1
        p.left_joystick_float(x / 100, sign * y / 100)
        p.right_joystick_float(u / 100, sign * v / 100)
        p.left_trigger(lt)
        p.right_trigger(rt)
        if self.ps:
            bits = (5, 6, 4, 7, 8, 9, 12, 13, 14, 15)
            buttons = hat(mask) | ((lt > 0) << 10) | ((rt > 0) << 11)
        else:
            bits = (12, 13, 14, 15, 8, 9, 5, 4, 6, 7, 0, 3, 1, 2)
            buttons = 0
        for i, bit in enumerate(bits):
            if mask & (1 << i):
                buttons |= 1 << bit
        p.report.wButtons = buttons
        p.update()

    def close(self):
        self.pad = None


# Generic Desktop / Game Pad. Ten buttons, six padding bits, hat (8 = null),
# four centered axes and two unsigned triggers. No vendor-specific identity.
DESCRIPTOR = bytes.fromhex("""
05 01 09 05 A1 01 05 09 19 01 29 0A 15 00 25 01 75 01 95 0A 81 02
75 06 95 01 81 03 05 01 09 39 25 07 35 00 46 3B 01 65 14 75 04 81 42
65 00 45 00 81 03 09 30 09 31 09 33 09 34 09 32 09 35
15 00 26 FF 00 75 08 95 06 81 02 C0
""")


def hid_report(frame):
    mask, *axes, lt, rt = frame
    return struct.pack(
        "<H7B", mask & 1023, hat(mask), *(128 + round(a * 1.27) for a in axes), lt, rt
    )


class MacPad:
    def __init__(self):
        ptr = c.c_void_p
        cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        io = c.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        self.release = cf.CFRelease
        self.release.argtypes = [ptr]
        self.release.restype = None
        cf.CFDataCreate.argtypes = [ptr, c.c_char_p, c.c_long]
        cf.CFDataCreate.restype = ptr
        cf.CFPropertyListCreateWithData.argtypes = [ptr, ptr, c.c_ulong, ptr, ptr]
        cf.CFPropertyListCreateWithData.restype = ptr
        io.IOHIDUserDeviceCreate.argtypes = [ptr, ptr]
        io.IOHIDUserDeviceCreate.restype = ptr
        self.send = io.IOHIDUserDeviceHandleReport
        self.send.argtypes = [ptr, c.c_char_p, c.c_long]
        self.send.restype = c.c_int
        raw = plistlib.dumps(
            dict(
                Product="PocketDeck Gamepad",
                Manufacturer="PocketDeck",
                Transport="Virtual",
                ReportDescriptor=DESCRIPTOR,
                PrimaryUsagePage=1,
                PrimaryUsage=5,
            )
        )
        data = cf.CFDataCreate(None, raw, len(raw))
        if not data:
            raise MemoryError
        try:
            props = cf.CFPropertyListCreateWithData(None, data, 0, None, None)
            if not props:
                raise ValueError
            try:
                self.device = io.IOHIDUserDeviceCreate(None, props)
            finally:
                self.release(props)
        finally:
            self.release(data)
        if not self.device:
            raise OSError("Virtual HID unavailable")

    def write(self, frame):
        data = hid_report(frame)
        if self.send(self.device, data, len(data)):
            raise OSError("HID report failed")

    def close(self):
        self.release(self.device)


class Keys:
    def __init__(self):
        import pyautogui

        self.ui = pyautogui
        self.held = set()

    def write(self, frame):
        mask, x, y, u, v, lt, rt = frame
        keys = [
            "space",
            "k",
            "j",
            "i",
            "q",
            "e",
            "tab",
            "enter",
            "shift",
            "f",
            "up",
            "right",
            "down",
            "left",
        ]
        active = {key for i, key in enumerate(keys) if mask & (1 << i)}
        for value, neg, pos in [
            (x, "a", "d"),
            (y, "w", "s"),
            (u, "left", "right"),
            (v, "up", "down"),
        ]:
            if abs(value) > 30:
                active.add(pos if value > 0 else neg)
        if lt:
            active.add("z")
        if rt:
            active.add("x")
        for key in self.held - active:
            self.ui.keyUp(key, _pause=False)
            self.held.remove(key)
        for key in active - self.held:
            self.ui.keyDown(key, _pause=False)
            self.held.add(key)

    def close(self):
        self.write(NEUTRAL)


def output(layout, mode):
    if mode == "dsu":
        from .dsu import DSUPad

        return DSUPad()
    if mode == "keys":
        return Keys()
    if sys.platform == "win32":
        return WindowsPad(layout)
    if sys.platform == "darwin":
        return MacPad()
    raise OSError


class Gamepad:
    def __init__(self):
        self.pad = None
        self.owner = None
        self.source = None
        self.info = None
        self.lock = threading.RLock()

    def assign(self, owner, layout, mode):
        if layout not in ("xbox", "ps") or mode not in ("native", "keys", "dsu"):
            raise ValueError
        with self.lock:
            self.close()
            self.pad = output(layout, mode)
            try:
                self.pad.write(NEUTRAL)
            except Exception:
                self.close()
                raise
            self.owner = owner
            self.info = dict(layout=layout, mode=mode)
            self.stop = threading.Event()
            threading.Thread(target=self._watch, args=(self.stop,), daemon=True).start()

    def _watch(self, stop):
        while not stop.wait(0.08):
            with self.lock:
                if (
                    not stop.is_set()
                    and self.source is not None
                    and time.monotonic() - self.last > 0.45
                ):
                    self.release(self.source)

    def input(self, owner, frame, source):
        if not isinstance(frame, list) or len(frame) != 7 or any(type(n) is not int for n in frame):
            raise ValueError
        if (
            not 0 <= frame[0] < 16384
            or any(abs(n) > 100 for n in frame[1:5])
            or any(not 0 <= n <= 255 for n in frame[5:])
        ):
            raise ValueError
        with self.lock:
            if owner != self.owner or self.pad is None or source is None:
                raise PermissionError
            self.source = source
            self.last = time.monotonic()
            try:
                self.pad.write(frame)
            except Exception as exc:
                self.close()
                raise ValueError from exc

    def release(self, source):
        with self.lock:
            if self.source is source and self.pad:
                self.source = None
                try:
                    self.pad.write(NEUTRAL)
                except Exception:
                    self.close()

    def close(self):
        with self.lock:
            self.owner = self.info = self.source = None
            if hasattr(self, "stop"):
                self.stop.set()
            if self.pad:
                with suppress(Exception):
                    self.pad.write(NEUTRAL)
                with suppress(Exception):
                    self.pad.close()
                self.pad = None
