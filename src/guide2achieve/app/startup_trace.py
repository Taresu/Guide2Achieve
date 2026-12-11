"""Record the last startup stage for portable-build troubleshooting."""

import os
import sys
from pathlib import Path


def record_startup_stage(stage: str, directory: Path | None = None, enabled: bool | None = None) -> None:
    if enabled is None:
        enabled = bool(getattr(sys, "frozen", False))
    if not enabled:
        return
    if sys.stderr is not None:  # console (debug) build: show each stage as it happens
        print(f"[Guide2Achieve] {stage}", file=sys.stderr, flush=True)
    directory = directory or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Guide2Achieve"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "startup-status.log").write_text(stage + "\n", encoding="utf-8")
    except OSError:
        pass
