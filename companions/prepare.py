"""Reproduce the two private companion builds without editing public checkouts."""

import argparse
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVISIONS = {
    "Downloadly": "04c2dba102392d8c6b49f7e720dab964fad12165",
    "SeeTheMusic": "6eec90602036587e5a4cf296c3d7b2ee4029d12a",
}


def prepare(name, destination):
    target = destination / name
    source = HERE.parents[1] / name
    if not (source / ".git").exists():
        source = f"https://github.com/SmileyyPK/{name}.git"
    subprocess.run(["git", "clone", "--no-checkout", source, target], check=True)
    subprocess.run(["git", "checkout", "--detach", REVISIONS[name]], cwd=target, check=True)
    subprocess.run(["git", "apply", HERE / (name + ".patch")], cwd=target, check=True)
    shutil.copyfile(HERE / "control.py", target / name.lower() / "control.py")
    shutil.copyfile(HERE / (name + "_checks.py"), target / "tests/test_local_controls.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("app", choices=REVISIONS)
    parser.add_argument("--out", type=Path, default=HERE.parent / "build" / "companions")
    args = parser.parse_args()
    prepare(args.app, args.out)
