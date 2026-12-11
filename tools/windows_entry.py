"""Entry point for the experimental Windows portable build."""

import os
import sys
import traceback
from pathlib import Path


def main() -> int:
    if "--smoke-test" in sys.argv:
        from PySide6.QtWidgets import QApplication
        from guide2achieve.ui.sound import assets_dir
        from guide2achieve.ui.trophies import trophy_path
        from guide2achieve.core.tiers import Tier
        from guide2achieve.ui.xinput import XInputSource
        import pynput.keyboard
        from guide2achieve import strings
        if strings.set_language("pt-BR") != "pt-BR":  # locales are imported dynamically
            return 1
        app = QApplication(sys.argv)
        if not trophy_path(Tier.GOLD).is_file() or not (assets_dir() / "sounds" / "trophy.wav").is_file():
            return 1
        return 0
    from guide2achieve.app.startup_trace import record_startup_stage
    record_startup_stage("loading_application")
    from guide2achieve.app.main import main as app_main
    return app_main()


def _pause_console_build() -> None:
    """Debug (console) build: keep the window open so the tester can read and copy the output."""
    if getattr(sys, "frozen", False) and sys.stdin is not None and "--smoke-test" not in sys.argv:
        try:
            input("\nPress Enter to close / Pressione Enter para fechar...")
        except (EOFError, OSError):
            pass


if __name__ == "__main__":
    if sys.stderr is not None:  # console build: report native crashes (Qt) that skip Python's except
        import faulthandler
        faulthandler.enable()
    try:
        code = main()
        _pause_console_build()
        sys.exit(code)
    except Exception:
        detail = traceback.format_exc()
        location = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Guide2Achieve" / "startup-error.log"
        try:
            location.parent.mkdir(parents=True, exist_ok=True)
            location.write_text(detail, encoding="utf-8")
            message = f"Guide2Achieve could not start. Diagnostic file: {location}\nReview the file before sharing it."
        except OSError:
            message = "Guide2Achieve could not start and could not save its diagnostic file."
        if sys.stderr is not None:
            print(detail, file=sys.stderr, flush=True)
            _pause_console_build()
        elif "--smoke-test" not in sys.argv:
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(None, message, "Guide2Achieve", 0x10)
            except Exception:
                pass
        sys.exit(1)
