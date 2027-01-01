# Repository Guidelines

## Project Structure & Module Organization

Guide2Achieve is a Python 3.13+ Linux desktop app that displays Steam achievement notifications. Source lives in `src/guide2achieve/`: `core/` contains achievement logic, `steam/` reads local Steam data, `services/` handles APIs and caching, `app/` coordinates application behavior, and `ui/` contains PySide6 interfaces. Assets are under `assets/`; generator scripts live in `tools/`. Tests mirror these areas in `tests/`.

## Build, Test, and Development Commands

- `uv sync` installs the project and development dependencies.
- `uv run guide2achieve` starts the tray application; local use requires Steam on Linux with X11.
- `QT_QPA_PLATFORM=offscreen uv run pytest` runs Qt tests offscreen; some input tests still require access to an X11 display.
- `QT_QPA_PLATFORM=offscreen uv run pytest tests/core/test_detector.py` runs one test module.
- `uv build` builds distributable packages.
- `uv run python tools/make_sounds.py` regenerates the original sounds.

## Coding Style & Naming Conventions

Follow existing Python conventions: four-space indentation, `snake_case` for modules and functions, and `PascalCase` for classes. Use type annotations where practical and keep domain logic separate from Qt widgets and external services. User-facing text lives in `src/guide2achieve/locales/` (English default, Portuguese (Brazil) option); add every new text to all locales and read it as `strings.NAME`. Code, comments, docs and commit messages are in English. No formatter or linter is configured in `pyproject.toml`.

## Testing Guidelines

Tests use pytest and pytest-qt. Name files `test_*.py` and test functions `test_*`; place them in the matching `tests/` subdirectory. Use the synthetic Steam data fixtures in `tests/conftest.py` instead of copying real Steam files. Add tests for behavior changes and run the full offscreen suite before submitting. No coverage threshold is configured.

## Branches

The repository has exactly two branches, locally and on GitHub:

- `experimental` is the staging branch and always the most up to date. Every change (features, fixes, docs) is committed there first and tested there.
- `main` holds only what is released. It moves forward from `experimental` when the maintainer approves a release, and nothing is committed straight to it.

`experimental` must always contain everything in `main`: check that `git log experimental..main` prints nothing. Do not create other branches. If one is unavoidable (for example, a parallel worktree), keep it local, merge it into `experimental` and delete it when the work ends. Before deleting a branch, check that `git log experimental..BRANCH` prints nothing, so no work is lost.

## Commit & Pull Request Guidelines

Commits use short Conventional Commit prefixes such as `fix:` and `feat:`, written in English (older commits are in Portuguese). Use atomic commits: each commit should contain one coherent, independently reviewable change. Follow Semantic Versioning for releases; document any breaking changes. Pull requests should describe the change and its motivation, list verification performed, link related issues when available, and include screenshots for visible UI changes.

## Internal Planning Is Never Committed

Specs, plans, roadmaps and brainstorming notes (including anything written to `docs/superpowers/`, `docs/plans/` or similar) stay local and must never be committed, pushed or attached to a release, whatever agent or tool produced them. `docs/superpowers/` is gitignored; do not force-add it. Before every commit, check `git status` for planning files.

## Security & Assets

Never commit Steam API keys, personal Steam data, or local settings. The app reads Steam files without modifying them. Preserve third-party asset attribution in `src/guide2achieve/assets/trophies/CREDITS.md` when changing trophy artwork.

## AI co-authorship in commits

Every commit an AI agent creates ends with a `Co-authored-by` trailer for that agent, after a blank line, so each commit shows which agent co-wrote it:

- Claude Code: `Co-Authored-By: Claude <model name> <noreply@anthropic.com>`
- Codex: `Co-authored-by: Codex <noreply@openai.com>`
- Google Antigravity: `Co-authored-by: Antigravity <antigravity@google.com>`

Only the agent that actually wrote the change signs it. Never add a trailer for another agent, and never rewrite published history to add trailers.
