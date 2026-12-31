import logging
import os
import sys

import pytest

from guide2achieve.app.log import setup_logging


@pytest.fixture
def clean_logger(monkeypatch):
    logger = logging.getLogger("guide2achieve")
    before, level = list(logger.handlers), logger.level
    monkeypatch.setattr(sys, "excepthook", lambda *a: None)
    yield logger
    for h in list(logger.handlers):
        if h not in before:
            logger.removeHandler(h)
            h.close()
    logger.setLevel(level)


def test_setup_writes_private_file(tmp_path, clean_logger):
    path = tmp_path / "new" / "g2a.log"
    assert setup_logging(path)
    logging.getLogger("guide2achieve.app.controller").info("Você ganhou")
    assert "Você ganhou" in path.read_text(encoding="utf-8")
    if os.name == "posix":
        assert path.stat().st_mode & 0o777 == 0o600


def test_setup_records_uncaught_exceptions(tmp_path, clean_logger):
    path = tmp_path / "g2a.log"
    setup_logging(path)
    try:
        raise RuntimeError("paint broke")
    except RuntimeError:
        sys.excepthook(*sys.exc_info())
    text = path.read_text(encoding="utf-8")
    assert "Traceback" in text and "paint broke" in text


def test_unwritable_log_does_not_stop_the_app(tmp_path, clean_logger):
    blocker = tmp_path / "file"
    blocker.write_text("")
    assert not setup_logging(blocker / "g2a.log")
