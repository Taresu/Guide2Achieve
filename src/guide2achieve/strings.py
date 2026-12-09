"""User-facing text for the active language.

Every module reads text as ``strings.NAME`` at call time, so switching the
language only needs ``set_language`` to run before the UI is built. The
texts themselves live in ``guide2achieve.locales``.
"""

from __future__ import annotations

from importlib import import_module

LANGUAGES = {"en": "English", "pt-BR": "Português (Brasil)"}
DEFAULT_LANGUAGE = "en"
_MODULES = {"en": "en", "pt-BR": "pt_br"}
_current = DEFAULT_LANGUAGE


def set_language(code: str) -> str:
    """Load the texts for ``code`` (unknown codes fall back to English). Returns the code in use."""
    global _current
    if code not in _MODULES:
        code = DEFAULT_LANGUAGE
    module = import_module(f"guide2achieve.locales.{_MODULES[code]}")
    globals().update({k: v for k, v in vars(module).items() if k.isupper()})
    _current = code
    return code


def language() -> str:
    return _current


def decimal(text: str) -> str:
    """Use the active language's decimal separator in a number written with '.' or ','."""
    return text.replace(".", DECIMAL_SEP).replace(",", DECIMAL_SEP)


set_language(DEFAULT_LANGUAGE)
