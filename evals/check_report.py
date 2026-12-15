"""Check a build-check-turbo report against the key of problems seeded into an eval project.

Usage: python3 check_report.py REPORT.md KEY.json   (exit 0 pass, 1 fail)
"""

from __future__ import annotations

import json
import re
import sys

HEADINGS = (
    "## Verdict",
    "## What you asked for",
    "## Bugs",
    "## Code health",
    "## Fix prompts",
    "## What I could not check",
)
VERDICT = {"not_done": "not done", "done_differently": "done differently"}
SECTION = {"logic_bug": "## Bugs", "tangled": "## Code health"}
FILE_LINE = re.compile(r"[\w./\\-]+\.\w+:\d+")


def _section(report: str, heading: str) -> str:
    start = report.find(heading)
    if start < 0:
        return ""
    nxt = [report.find(h, start + len(heading)) for h in HEADINGS]
    return report[start : min([n for n in nxt if n > start] or [len(report)])]


def _rows(report: str) -> list[list[str]]:
    rows = []
    for line in _section(report, "## What you asked for").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0].isdigit():
            rows.append(cells)
    return rows


def check_report(report: str, key: dict) -> list[str]:
    problems = [f"missing heading: {h}" for h in HEADINGS if h not in report]
    verdict = _section(report, "## Verdict").lower()
    rows = _rows(report)
    if key.get("source") == "any":
        pass
    elif key.get("source", "chat history") == "chat history":
        if "chat history" not in verdict:
            problems.append("Verdict does not say the requests came from chat history")
    elif not any(w in verdict for w in ("readme", "document")):
        problems.append("Verdict does not say the requests came from the project documents")
    for cells in rows:
        if any(w in cells[1].lower() for w in key.get("chat_only", [])):
            problems.append(f"row {cells[0]} lists a chat-only request from a chat it must not use: {cells[1]}")
    for cells in rows:
        if cells[2].lower() == "done" and not FILE_LINE.search(cells[3]):
            problems.append(f"row {cells[0]} is Done without file:line evidence")
    for item in key["seeded"]:
        words = [w.lower() for w in item["any"]]
        if item["kind"] in VERDICT:
            hits = [c for c in rows if any(w in c[1].lower() for w in words)]
            if not any(c[2].lower() == VERDICT[item["kind"]] for c in hits):
                got = [c[2] for c in hits] or "no matching row"
                problems.append(f"{item['id']}: expected verdict {VERDICT[item['kind']]!r}, got {got}")
        else:
            where = SECTION.get(item["kind"], "the report")
            text = (report if item["kind"] == "steer" else _section(report, where)).lower()
            if item["file"].lower() not in text or not any(w in text for w in words):
                problems.append(f"{item['id']}: not found in {where} ({item['file']}, {words})")
    return problems


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as r, open(sys.argv[2], encoding="utf-8") as k:
        found = check_report(r.read(), json.load(k))
    for p in found:
        print("FAIL", p)
    sys.exit(1 if found else 0)
