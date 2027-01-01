"""The version as the app shows it: "0.3.0", or with the build when it isn't a release."""

from __future__ import annotations

import sys

from guide2achieve import __version__, strings
from guide2achieve.app.updater import Installed, installed


def version_text(copy: Installed | None = None) -> str:
    copy = installed() if copy is None else copy
    if getattr(sys, "frozen", False):
        kind = strings.VERSION_PORTABLE
    elif copy.editable:
        kind = strings.VERSION_DEV
    elif copy.sha or copy.branch:
        kind = strings.VERSION_TEST.format(build=copy.sha[:7] or copy.branch)
    else:
        return __version__
    return f"{__version__} ({kind})"
