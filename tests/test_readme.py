import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_logo_exists():
    m = re.search(r'<img src="([^"]+)"', README)
    assert m and (ROOT / m.group(1)).is_file()


def test_four_mermaid_diagrams():
    assert README.count("```mermaid") >= 4


def test_headings():
    for h in (
        "## What it does",
        "## Your data stays on your machine",
        "## Install",
        "## Use",
        "## How it works",
        "## FAQ",
        "## License",
    ):
        assert h in README, h


def test_one_step_install_line():
    assert "/plugin install build-check --marketplace solvarsaurus/build-check" in README


def test_no_private_refs():
    for bad in ("/home/", "/mnt/", "/media/", "TOOLBOX", "data360", "Co-Authored"):
        assert bad not in README, bad
