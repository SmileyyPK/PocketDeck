"""Tray lifecycle, login preference and foreground application matching."""

import os
import plistlib
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path


def login_path():
    if sys.platform == "darwin":
        return Path.home() / "Library/LaunchAgents/pl.smileyy.pocketdeck.plist"
    return (
        Path(os.environ.get("APPDATA", ""))
        / "Microsoft/Windows/Start Menu/Programs/Startup/PocketDeck.lnk"
    )


def login(enabled):
    path = login_path()
    if not enabled:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    args = [sys.executable]
    if not getattr(sys, "frozen", False):
        args.extend(["-m", "pocketdeck"])
    args.extend(a for a in sys.argv[1:] if a not in ("--settings", "--background"))
    args.append("--background")
    cwd = str(Path(__file__).resolve().parents[1])
    if getattr(sys, "frozen", False):
        cwd = str(Path(sys.executable).parent)
    if sys.platform == "darwin":
        path.write_bytes(
            plistlib.dumps(
                dict(
                    Label="pl.smileyy.pocketdeck",
                    ProgramArguments=args,
                    WorkingDirectory=cwd,
                    RunAtLoad=True,
                )
            )
        )
    else:
        script = """$ErrorActionPreference="Stop"
$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:PD_LINK)
$s.TargetPath=$env:PD_EXE
$s.Arguments=$env:PD_ARGS
$s.WorkingDirectory=$env:PD_DIR
$s.Save()"""
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            env=dict(
                os.environ,
                PD_LINK=str(path),
                PD_EXE=args[0],
                PD_ARGS=subprocess.list2cmdline(args[1:]),
                PD_DIR=cwd,
            ),
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=True,
        )


def foreground():
    if sys.platform == "darwin":
        from AppKit import NSWorkspace

        return str(NSWorkspace.sharedWorkspace().frontmostApplication().localizedName())
    import ctypes

    import psutil

    pid = ctypes.c_ulong()
    api = ctypes.windll.user32
    api.GetForegroundWindow.restype = ctypes.c_void_p
    api.GetWindowThreadProcessId(ctypes.c_void_p(api.GetForegroundWindow()), ctypes.byref(pid))
    return Path(psutil.Process(pid.value).name()).stem


def match(deck, name):
    with deck.lock:
        if deck.pinned or not name:
            return
        for i, p in enumerate(deck.config["profiles"]):
            names = [s.strip().casefold() for s in p.get("apps", "").split(",")]
            if name.casefold() in names:
                if i != deck.config["selected"]:
                    deck.save(dict(deck.config, selected=i))
                return


def run(deck, url, background):
    def open_editor(*_):
        webbrowser.open(url)

    def quit_app(*_):
        deck.automation.cancel.set()
        deck.closed = True

    icon = None
    try:
        import pystray
        from PIL import Image

        lang = deck.config["lang"] == "pl"
        icon = pystray.Icon(
            "PocketDeck",
            Image.open(Path(__file__).parent / "web/icon.png"),
            "PocketDeck",
            pystray.Menu(
                pystray.MenuItem("Edytor" if lang else "Editor", open_editor, default=True),
                pystray.MenuItem("Zakończ" if lang else "Quit", quit_app),
            ),
        )
    except (ImportError, OSError):
        pass
    if not background or not icon:
        open_editor()

    def monitor():
        while not deck.closed:
            if not deck.pinned:
                try:
                    match(deck, foreground())
                except Exception:
                    deck.pinned = True
            threading.Event().wait(0.75)
        if icon:
            icon.stop()

    if icon:
        threading.Thread(target=monitor, daemon=True).start()
        icon.run()
    else:
        monitor()
