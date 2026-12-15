import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
MANIFESTS = [ROOT / ".claude-plugin" / "marketplace.json", ROOT / "plugin" / ".claude-plugin" / "plugin.json"]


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


def test_turbo_names():
    assert "/plugin install build-check-turbo --marketplace solvarsaurus/build-check-turbo" in README
    assert "solvarsaurus/build-check-turbo/actions/workflows/ci.yml/badge.svg" in README
    assert "git clone https://github.com/solvarsaurus/build-check-turbo.git" in README
    assert "/build-check-turbo" in README
    assert "/plugin uninstall build-check@build-check" in README
    # the one allowed Lite link is the plain "see also" URL
    lite = "https://github.com/solvarsaurus/build-check"
    assert README.count(lite + ")") + README.count(lite + "\n") + README.count(lite + " ") >= 1
    stray = re.findall(r"solvarsaurus/build-check(?!-turbo)(?![\w-])", README)
    assert len(stray) == 1, stray


def test_no_private_refs():
    for bad in ("/home/", "/mnt/", "/media/", "Co-Authored"):
        assert bad not in README, bad


def test_download_install_makes_skills_folder_first():
    assert README.index("mkdir -p ~/.claude/skills") < README.index(
        "cp -r build-check-turbo/plugin/skills/build-check-turbo ~/.claude/skills/"
    )
    win = 'New-Item -ItemType Directory -Force "$env:USERPROFILE\\.claude\\skills" | Out-Null'
    assert README.index(win) < README.index("Copy-Item -Recurse")


def test_no_false_privacy_claims():
    files = [README, *(p.read_text(encoding="utf-8") for p in MANIFESTS)]
    files.append((ROOT / "plugin" / "skills" / "build-check-turbo" / "SKILL.md").read_text(encoding="utf-8"))
    files.append((ROOT / "plugin" / "README.md").read_text(encoding="utf-8"))
    for text in files:
        assert "leaves your machine" not in text and "leaves the machine" not in text
        assert "leaves this machine" not in text and "leaves their machine" not in text
    assert "sends nothing to anyone new" in README
    assert "only code it ships" not in README


def test_assistant_is_called_agent():
    """No vendor name in shipped text: only the `.claude` folder path and `CLAUDE_*` variables."""
    texts = {"README.md": README}
    for p in [*(ROOT / "plugin").rglob("*.md"), *MANIFESTS]:
        texts[str(p.relative_to(ROOT))] = p.read_text(encoding="utf-8")
    # The [c] and [o] keep this file from matching its own pattern.
    vendor = re.compile(r"(?<![.\w])[c]laude(?!_)|anthr[o]pic", re.IGNORECASE)
    for name, text in texts.items():
        for i, line in enumerate(text.splitlines(), 1):
            assert not vendor.search(line), f"{name}:{i}: {line}"
