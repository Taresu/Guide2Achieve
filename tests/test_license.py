import tomllib
from pathlib import Path

import pytest

from guide2achieve.locales import en, pt_br

ROOT = Path(__file__).resolve().parents[1]


def test_package_ships_the_gpl_and_the_brand_rules():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["license"] == "GPL-3.0-only"
    assert {"LICENSE", "TRADEMARK.md"} <= set(project["license-files"])
    assert "GNU GENERAL PUBLIC LICENSE" in (ROOT / "LICENSE").read_text()
    assert (ROOT / "TRADEMARK.md").is_file()


@pytest.mark.parametrize("texts", (en, pt_br))
def test_about_names_the_license(texts):
    assert "GPL-3.0" in texts.ABOUT_LEGAL and "MIT" not in texts.ABOUT_LEGAL
