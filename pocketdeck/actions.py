"""Fixed operating-system actions. No client-supplied scripts or key codes."""

import subprocess
import sys


def execute(action):
    if sys.platform == "darwin":
        if action in ("prev", "next"):
            direction = "next" if action == "next" else "previous"
            script = f"""if application "Keynote" is not running then error "Keynote"
tell application "Keynote"
 if not frontmost or not playing then error "Start presentation"
 show {direction}
end tell"""
        elif action == "play":
            script = 'tell application "Music" to playpause'
        else:
            delta = {"up": 5, "down": -5}[action]
            script = f"""set v to (output volume of (get volume settings)) + ({delta})
if v < 0 then set v to 0
if v > 100 then set v to 100
set volume output volume v"""
        cmd = ["/usr/bin/osascript", "-e", script]
    elif sys.platform == "win32":
        if action in ("prev", "next"):
            direction = "Next" if action == "next" else "Previous"
            script = (
                """$ErrorActionPreference='Stop'
Add-Type 'using System; using System.Runtime.InteropServices; public class PD { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); }'
$app=[Runtime.InteropServices.Marshal]::GetActiveObject('PowerPoint.Application')
$show=$app.SlideShowWindows.Item(1)
if ([PD]::GetForegroundWindow().ToInt64() -ne $show.HWND) {exit 1}
$show.View."""
                + direction
                + "()"
            )
        else:
            key = {"play": 179, "up": 175, "down": 174}[action]
            script = (
                """Add-Type 'using System.Runtime.InteropServices; public class PD { [DllImport("user32.dll")] public static extern void keybd_event(byte k,byte s,uint f,int e); }'
"""
                + f"[PD]::keybd_event({key},0,0,0);[PD]::keybd_event({key},0,2,0)"
            )
        cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script]
    else:
        raise OSError("Unsupported system")
    subprocess.run(
        cmd,
        check=True,
        timeout=6,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
