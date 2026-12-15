"""Proof of the safety promise: nothing shipped in plugin/skills/ can reach the network."""

import ast
import re
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugin" / "skills"
ALLOWED = {"__future__", "json", "sys", "os", "pathlib", "argparse", "datetime", "re"}
BANNED_CALLS = {"__import__", "exec", "eval", "compile"}
BANNED_OS = {"system", "popen", "startfile"}
BANNED_OS_PREFIX = ("exec", "spawn", "posix_spawn", "fork")
BANNED_MD = [
    re.compile(p)
    for p in (r"\bcurl\b", r"\bwget\b", "WebFetch", "WebSearch", r"\bgit\s+push\b", r"\bgh\s", r"\bpip3?\s+install\b")
]


def is_os_attr(node) -> bool:
    return isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "os"


def bad_imports(path: Path) -> list:
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in BANNED_CALLS:
            found.append(f"{path}:{node.lineno}: call to {node.func.id}")
        elif is_os_attr(node) and (node.attr in BANNED_OS or node.attr.startswith(BANNED_OS_PREFIX)):
            found.append(f"{path}:{node.lineno}: os.{node.attr}")
        found += [f"{path}:{node.lineno}: import {n}" for n in names if n.split(".")[0] not in ALLOWED]
    return found


def bad_words(path: Path) -> list:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [f"{path}:{i}: {w.pattern!r}" for i, line in enumerate(lines, 1) for w in BANNED_MD if w.search(line)]


def test_python_imports_allowlisted():
    found = [f for p in SKILLS.rglob("*.py") for f in bad_imports(p)]
    assert found == []


def test_no_banned_words_in_shipped_files():
    found = [f for p in SKILLS.rglob("*") if p.suffix in (".md", ".py") for f in bad_words(p)]
    assert found == []


def test_only_one_script_ships():
    code = sorted(p.relative_to(SKILLS).as_posix() for p in SKILLS.rglob("*") if p.is_file() and p.suffix != ".md")
    code = [c for c in code if "__pycache__" not in c]
    assert code == ["build-check-turbo/scripts/extract_requests.py"]


def test_guard_catches_violation(tmp_path):
    py = tmp_path / "x.py"
    py.write_text(
        "import socket\nfrom urllib import request\neval('1')\nimport os\nos.system('x')\nos.popen('x')\n"
        "os.execvp('x', [])\nos.posix_spawn('x', [], {})\nos.fork()\nos.path.join('a')\n# curl x\n",
        encoding="utf-8",
    )
    assert len(bad_imports(py)) == 8  # os.path stays allowed
    assert len(bad_words(py)) == 1
    md = tmp_path / "x.md"
    md.write_text(
        "run curl https://example.com\nthen git push\nok: high enough, though\ngh pr create\n", encoding="utf-8"
    )
    assert len(bad_words(md)) == 3
