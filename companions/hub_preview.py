"""Populate a disposable copy of the Hub with real, private PocketDeck captures."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def preview(folder, shots):
    if (folder / ".git").exists() or folder.resolve() == Path(__file__).resolve().parents[
        2
    ] / "SmileyyHub":
        raise ValueError("Use a separate git archive of the Hub")
    for n in (1, 2):
        shutil.copy(shots / f"pocketdeck-{n}.jpg", folder / "smileyyhub/assets/shots")
    subprocess.run([sys.executable, "scripts/make_catalog.py"], cwd=folder, check=True)
    test = folder / "tests/test_window.py"
    source = test.read_text("utf8")
    source = source.replace(
        'teaser_title.text().endswith(": 12")',
        'teaser_title.text().endswith(f": {len(window.modules)-1}")',
    )
    if "test_pocketdeck_preview" not in source:
        source += """

def test_pocketdeck_preview(window,qapp):
    from smileyyhub.widgets import RoundedImage
    window.resize(1360,1080)
    window.show()
    window.open_details("pocketdeck")
    qapp.processEvents()
    shots=[w for w in window.detail_page.findChildren(RoundedImage) if w.isVisible()]
    assert len(shots)==2
    assert all(not w._pixmap.isNull() for w in shots)
    assert window.grab().save("pocketdeck-preview.png")
"""
    test.write_text(source, "utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("shots", type=Path)
    args = parser.parse_args()
    preview(args.folder, args.shots)
