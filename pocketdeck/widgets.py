import os
import shutil
import time

from . import companions

try:
    import psutil
except ImportError:
    psutil = None


class Metrics:
    def __init__(self):
        self.last = None
        self.values = {}

    def read(self, tiles=()):
        now = time.monotonic()
        if self.last and now - self.last[0] < 1:
            return self.values
        data = {"disk": f"{shutil.disk_usage(os.path.expanduser('~')).free / 2**30:.1f} GB"}
        if any(t["action"] == "downloadly" for t in tiles):
            companions.mailbox().mkdir(parents=True, exist_ok=True)
            job = companions.status("downloadly")
            if job:
                data["downloadly"] = (
                    "Ⅱ " if job.get("state") == "paused" else "↓ "
                ) + f"{job.get('progress', 0):.0%}"
        if psutil:
            try:
                data["cpu"] = f"{psutil.cpu_percent():.0f}%"
                data["ram"] = f"{psutil.virtual_memory().percent:.0f}%"
                net = psutil.net_io_counters()
                if self.last:
                    dt, old = now - self.last[0], self.last[1]
                    for name, attr in [("download", "bytes_recv"), ("upload", "bytes_sent")]:
                        speed = max(0, getattr(net, attr) - getattr(old, attr)) / dt
                        data[name] = f"{speed / 1e6:.2f} MB/s"
                self.last = now, net
                battery = psutil.sensors_battery()
                if battery:
                    data["battery"] = (
                        "⚡ " if battery.power_plugged else ""
                    ) + f"{battery.percent:.0f}%"
                for sensors in getattr(psutil, "sensors_temperatures", dict)().values():
                    if sensors:
                        data["temp"] = f"{sensors[0].current:.0f} °C"
                        break
                if any(t["action"] == "appLoad" for t in tiles):
                    highest = 0
                    for proc in psutil.process_iter():
                        try:
                            cpu = proc.cpu_percent()
                            if cpu > highest:
                                data["appLoad"] = f"{proc.name()} {cpu:.0f}%"
                                highest = cpu
                        except psutil.Error:
                            continue
            except (OSError, psutil.Error, AttributeError, NotImplementedError):
                pass
        self.values = data
        return data


class Countdown:
    def __init__(self):
        self.clear()

    def clear(self):
        self.end = None
        self.remaining = 0
        self.mode = ""

    def read(self, now):
        if self.end is not None:
            self.remaining = max(0, self.end - now)
            if not self.remaining:
                self.end = None
        return dict(mode=self.mode, left=int(self.remaining + 0.999), active=self.end is not None)

    def toggle(self, now, mode, minutes):
        self.read(now)
        if self.mode == mode and self.end is not None:
            self.end = None
            return
        if mode != self.mode or not self.remaining:
            self.remaining = minutes * 60
        self.mode = mode
        self.end = now + self.remaining
