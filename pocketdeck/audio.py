"""Read audio state in a worker only when a profile displays it."""

import subprocess
import sys
import time


def read_levels():
    if sys.platform == "darwin":
        output = subprocess.check_output(
            [
                "osascript",
                "-e",
                "set v to get volume settings\nreturn {output volume of v,input volume of v}",
            ],
            text=True,
            timeout=3,
        )
        volume, mic = output.strip().split(", ")
        return dict(volume=int(volume), muted=int(mic) == 0)
    from pycaw.pycaw import AudioUtilities

    volume = AudioUtilities.GetSpeakers().EndpointVolume.GetMasterVolumeLevelScalar()
    mic = AudioUtilities.GetMicrophone()
    return dict(
        volume=round(volume * 100), muted=bool(mic.EndpointVolume.GetMute()) if mic else None
    )


def watch(deck):
    while not deck.closed:
        cfg = deck.config
        if any(t["action"] in ("level", "mic") for t in cfg["profiles"][cfg["selected"]]["tiles"]):
            try:
                deck.audio = read_levels()
            except Exception:
                deck.audio = {}
        else:
            deck.audio = {}
        time.sleep(2)
