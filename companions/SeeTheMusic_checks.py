import json
import time
from types import SimpleNamespace
from unittest.mock import Mock

from seethemusic.control import Mailbox


def test_local_style(tmp_path):
    from seethemusic.app import MainWindow

    window = SimpleNamespace(
        mailbox=Mailbox("seethemusic", tmp_path),
        style="auto",
        style_segments=Mock(),
        _set_style=Mock(),
    )
    (tmp_path / "seethemusic.request").write_text(json.dumps(dict(time=time.time(), op="neon")))
    MainWindow._poll_controls(window)
    window.style_segments.select.assert_called_once_with("neon")
    window._set_style.assert_called_once_with("neon")
