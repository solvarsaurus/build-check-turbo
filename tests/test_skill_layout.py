import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "plugin" / "skills" / "build-check-turbo"
SKILL = SKILL_DIR / "SKILL.md"
HEADINGS = [
    "## Verdict",
    "## What you asked for",
    "## Bugs",
    "## Code health",
    "## Fix prompts",
    "## What I could not check",
]


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def frontmatter(p: Path) -> dict:
    parts = read(p).split("---\n")
    assert parts[0] == "", "SKILL.md must start with a --- line"
    return dict(line.split(":", 1) for line in parts[1].strip().splitlines() if ":" in line and line[0] != " ")


def test_frontmatter():
    fm = {k.strip(): v.strip() for k, v in frontmatter(SKILL).items()}
    assert fm["name"] == "build-check-turbo"
    assert 0 < len(fm["description"]) <= 1024
    assert fm["allowed-tools"] == "Read, Grep, Glob"


def test_references_exist():
    refs = set(re.findall(r"references/[\w-]+\.md", read(SKILL)))
    assert refs == {"references/rubric-logic.md", "references/rubric-health.md", "references/report-format.md"}
    for r in refs:
        assert (SKILL_DIR / r).is_file(), r


def test_skill_states_fallback_and_never_list():
    body = read(SKILL)
    assert "fallback" in body.lower()
    assert "The agent said it was done" in body
    assert "scripts/extract_requests.py" in body


def test_report_headings():
    text = read(SKILL_DIR / "references" / "report-format.md")
    positions = [text.find(h) for h in HEADINGS]
    assert -1 not in positions, dict(zip(HEADINGS, positions))
    assert positions == sorted(positions)


def test_manifests():
    plugin = json.loads(read(ROOT / "plugin" / ".claude-plugin" / "plugin.json"))
    market = json.loads(read(ROOT / ".claude-plugin" / "marketplace.json"))
    assert plugin["name"] == "build-check-turbo"
    assert market["name"] == "build-check-turbo"
    assert market["plugins"][0]["name"] == "build-check-turbo"
    repo = "https://github.com/solvarsaurus/build-check-turbo"
    assert plugin["homepage"] == repo
    assert plugin["repository"] == repo
    assert market["plugins"][0]["source"] == "./plugin"


def test_skill_md_short():
    assert len(read(SKILL).splitlines()) < 500
