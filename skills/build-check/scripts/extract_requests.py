"""List what you asked Claude Code to do in one project, from its local chat history.

Usage: python3 extract_requests.py <project-path> [--config-dir DIR]

It reads only the chat files of the project you name (and of folders inside it).
It prints a JSON list of {session, timestamp, text} to stdout and a short count to stderr.
It writes no file and makes no network call: it imports nothing that can reach a network.

Exit codes: 0 ok, 1 no chat history found for this project, 2 the project path is not a folder.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

KNOWN_TYPES = {
    "user", "assistant", "system", "attachment", "summary", "mode", "file-history-snapshot",
    "queue-operation", "last-prompt", "ai-title", "custom-title", "progress",
}  # fmt: skip
DROP_FLAGS = ("isMeta", "isSidechain", "isCompactSummary", "isVisibleInTranscriptOnly")
WRAPPERS = ("<task-notification>", "<local-command-stdout>", "<local-command-caveat>", "<local-command-stderr>")
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.DOTALL)


def project_slug(path: str) -> str:
    """Claude Code names a project's chat folder after its path: every non-alphanumeric character becomes '-'."""
    # ponytail: very long paths may be shortened by Claude Code; the prefix match below still finds them
    # only when the start of the slug is kept.
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def config_dir(env: dict | None = None) -> Path:
    env = os.environ if env is None else env
    return Path(env["CLAUDE_CONFIG_DIR"]) if env.get("CLAUDE_CONFIG_DIR") else Path.home() / ".claude"


def _norm(p: str) -> str:
    return os.path.normcase(os.path.realpath(p))


def is_inside(cwd: str, project: Path) -> bool:
    """True when cwd is the project folder or a folder inside it (symlinks and, on Windows, case resolved)."""
    root = _norm(str(project))
    for c in {_norm(cwd), os.path.normcase(os.path.abspath(cwd))}:
        if c == root or c.startswith(root.rstrip(os.sep) + os.sep):
            return True
    return False


def _records(path: Path):
    """Yield each line parsed as JSON, or None for a line that is not JSON."""
    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                yield None
                continue
            yield rec if isinstance(rec, dict) else None


def session_cwd(path: Path) -> str | None:
    """The folder the session ran in. Reading stops at the first record that names it."""
    for rec in _records(path):
        if rec is not None and isinstance(rec.get("cwd"), str):
            return rec["cwd"]
    return None


def prompt_text(rec: dict) -> str | None:
    """The words the user typed in this record, or None when the record is not a user prompt."""
    if rec.get("type") != "user" or any(rec.get(f) for f in DROP_FLAGS):
        return None
    content = (rec.get("message") or {}).get("content")
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    if not isinstance(content, str):
        return None
    text = REMINDER.sub("", content).strip()
    if text.startswith(WRAPPERS):
        return None
    if "<command-name>" in text:
        m = ARGS.search(text)
        text = m.group(1).strip() if m else ""
    return text or None


def extract(project: Path, cfg: Path) -> tuple[list[dict], dict[str, int]]:
    counts = {"files": 0, "malformed": 0, "skipped": 0}
    found: list[dict] = []
    root = cfg / "projects"
    slugs = {project_slug(str(project.absolute())), project_slug(os.path.realpath(project))}
    folders = [d for d in (root.iterdir() if root.is_dir() else []) if d.is_dir()]
    for folder in sorted(f for f in folders if any(f.name == s or f.name.startswith(s + "-") for s in slugs)):
        for f in sorted(folder.glob("*.jsonl")):  # top level only: subfolders hold subagent chats
            cwd = session_cwd(f)
            if cwd is None or not is_inside(cwd, project):
                continue
            counts["files"] += 1
            for rec in _records(f):
                if rec is None:
                    counts["malformed"] += 1
                    continue
                if rec.get("type") not in KNOWN_TYPES:
                    counts["skipped"] += 1
                    continue
                text = prompt_text(rec)
                if text:
                    found.append({"session": f.stem, "timestamp": str(rec.get("timestamp", "")), "text": text})
    found.sort(key=lambda r: r["timestamp"])
    return found, counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project")
    ap.add_argument("--config-dir", help="Claude Code config folder (default: $CLAUDE_CONFIG_DIR or ~/.claude)")
    a = ap.parse_args(argv)
    project = Path(a.project).expanduser()
    if not project.is_dir():
        print(f"not a folder: {project}", file=sys.stderr)
        return 2
    found, counts = extract(project, Path(a.config_dir) if a.config_dir else config_dir())
    print(" ".join(f"{k}={v}" for k, v in counts.items()), file=sys.stderr)
    if not counts["files"]:
        return 1
    print(json.dumps(found, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
