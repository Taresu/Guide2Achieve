"""HTTP mínimo (stdlib) usado pelos caches."""

from __future__ import annotations

import os
import tempfile
import urllib.request
from collections.abc import Callable
from pathlib import Path

HttpGet = Callable[[str], bytes]


class HttpError(Exception):
    """Resposta HTTP não-2xx. Não guarda a URL (pode conter a chave da API)."""

    def __init__(self, status: int, body: bytes = b"") -> None:
        super().__init__(f"HTTP {status}")
        self.status = status
        self.body = body


def http_get(url: str, timeout: float = 5.0) -> bytes:
    import urllib.error

    req = urllib.request.Request(url, headers={"User-Agent": "Guide2Achieve"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        raise HttpError(e.code, body) from None


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
