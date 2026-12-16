"""Explicit read-only fetch of pinned public research material. No contest API."""

from pathlib import Path
import argparse
import json
import subprocess
import tempfile
from .experiments import digest


def fetch(dest):
    cfg = json.loads(Path("missions/open.json").read_bytes())
    for rel, expected in cfg["files"].items():
        path = dest / rel
        if path.exists():
            if digest(path) != expected:
                raise ValueError(f"refuse to replace changed file {rel}")
            continue
        url = f"{cfg['source']}/resolve/{cfg['revision']}/{rel}"
        path.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile(dir=path.parent) as f:
            subprocess.run(
                [
                    "curl",
                    "--proto",
                    "=https",
                    "--max-time",
                    "60",
                    "--retry",
                    "1",
                    "-fsSL",
                    url,
                    "-o",
                    f.name,
                ],
                check=True,
            )
            if digest(Path(f.name)) != expected:
                raise ValueError("unexpected digest " + rel)
            path.hardlink_to(f.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dest", type=Path, default=Path("data/open"))
    fetch(p.parse_args().dest)
