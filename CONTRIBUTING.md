# Contributing

Thanks for helping make Guide2Achieve better! Contributions of all sizes are welcome. Please look for an existing issue or open one for your proposed change; this gives everyone a place to discuss and coordinate the work.

## Setup

On Linux with X11, install Python 3.13+, [uv](https://docs.astral.sh/uv/) and Steam. Clone the repository with the address from GitHub's **Code** button, enter the folder and run:

```bash
uv sync
uv run guide2achieve
```

## Development and tests

The repository has two branches: `main` holds what is released, and `experimental` is where everything is put together and tested first. Fork the repository, start from `experimental` and open your pull request against it. Keep achievement logic in `core/`, Steam integration in `steam/` or `services/`, and the interface in `ui/`. Follow the existing Python style and add tests for behavior changes.

```bash
QT_QPA_PLATFORM=offscreen uv run pytest
QT_QPA_PLATFORM=offscreen uv run pytest tests/core/test_detector.py
```

Some input tests use `pynput` and still need access to an X11 session, even with Qt in offscreen mode.

Use synthetic data and the fixtures in `tests/conftest.py`; never commit real Steam files, keys, tokens, personal settings or logs with private data.

## Translations

The interface is in English by default, with Portuguese (Brazil) available from the tray's **Language / Idioma** menu. All texts live in `src/guide2achieve/locales/`: one module per language, all with the same names. To add a language, copy `en.py`, translate the values, and register it in `LANGUAGES` and `_MODULES` in `src/guide2achieve/strings.py`. `tests/test_strings.py` checks that every language defines the same texts.

## Commits and pull requests

Make atomic commits: each one should be a single coherent, reviewable change. Use short Conventional Commit messages, such as `fix: keep sort order after refresh` or `feat: add rarity filter`.

Please link every pull request to a related issue. If one does not exist, open an issue first, even for a small change. You can use `Closes #123` in the pull request description when merging it resolves that issue. If you are unsure how to do this, feel free to open a pull request or ask for help; we will help you get it linked.

In the pull request, describe the problem and the solution, say how you tested it, and include screenshots for visual changes. Keep personal information out of screenshots. Report security issues privately as described in [SECURITY.md](SECURITY.md), rather than opening a public issue.

Versions follow [SemVer 2.0.0](https://semver.org/). While the version is `0.y.z`, the public behavior may still change; describe incompatibilities in the release notes. After `1.0.0`, bump MAJOR for incompatible changes, MINOR for compatible features and PATCH for compatible fixes. A released version is never changed.

## License and assets

Only contribute content you have the right to share under the applicable license. The code, icons and sounds use the GNU GPL, version 3 only (`GPL-3.0-only`), and by sending a contribution you agree to license it the same way; you keep your copyright. The name and the logo follow [TRADEMARK.md](TRADEMARK.md).

To report a security issue, follow the private process in [SECURITY.md](SECURITY.md).
