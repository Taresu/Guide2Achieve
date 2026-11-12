"""Chave da Steam Web API do usuário: arquivo próprio com permissão 0600, nunca em log."""

from __future__ import annotations

import os
from pathlib import Path


def key_path() -> Path:
    from guide2achieve.app.settings import config_dir

    return config_dir() / "steam_api_key"


def load_key(path: Path | None = None) -> str | None:
    try:
        key = (path or key_path()).read_text().strip()
    except OSError:
        return None
    return key or None


def save_key(key: str, path: Path | None = None) -> None:
    path = path or key_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key.strip())
    os.chmod(path, 0o600)


def delete_key(path: Path | None = None) -> None:
    (path or key_path()).unlink(missing_ok=True)
