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
        "## What it reads and sends",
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
    for bad in ("/home/", "/mnt/", "/media/", "Co-Authored"):
        assert bad not in README, bad


def test_download_install_makes_skills_folder_first():
    assert README.index("mkdir -p ~/.claude/skills") < README.index(
        "cp -r build-check/skills/build-check ~/.claude/skills/"
    )
    win = 'New-Item -ItemType Directory -Force "$env:USERPROFILE\\.claude\\skills" | Out-Null'
    assert README.index(win) < README.index("Copy-Item -Recurse")


def test_no_false_privacy_claims():
    files = [README, *(p.read_text(encoding="utf-8") for p in (ROOT / ".claude-plugin").glob("*.json"))]
    files.append((ROOT / "skills" / "build-check" / "SKILL.md").read_text(encoding="utf-8"))
    for text in files:
        assert "leaves your machine" not in text and "leaves the machine" not in text
        assert "leaves this machine" not in text and "leaves their machine" not in text
    assert "sends nothing to anyone new" in README
    assert "only code it ships" not in README


def test_assistant_is_called_agent():
    """No vendor name in shipped text: only the `.claude` folder path and `CLAUDE_*` variables."""
    texts = {"README.md": README}
    for p in [*(ROOT / "skills").rglob("*.md"), *(ROOT / ".claude-plugin").glob("*.json")]:
        texts[str(p.relative_to(ROOT))] = p.read_text(encoding="utf-8")
    # The [c] and [o] keep this file from matching its own pattern.
    vendor = re.compile(r"(?<![.\w])[c]laude(?!_)|anthr[o]pic", re.I)
    for name, text in texts.items():
        for i, line in enumerate(text.splitlines(), 1):
            assert not vendor.search(line), f"{name}:{i}: {line}"
