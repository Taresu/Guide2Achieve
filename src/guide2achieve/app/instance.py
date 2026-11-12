"""Garante uma única instância (evita notificações e sons em dobro)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QLockFile


def acquire_single_instance(lock_path: Path, wait_ms: int = 100) -> QLockFile | None:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(lock_path))
    lock.setStaleLockTime(0)  # lock de processo morto é removido automaticamente
    return lock if lock.tryLock(wait_ms) else None
