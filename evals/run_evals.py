"""Run build-check-turbo headless on each seeded eval project and score the report.

Usage: AGENT_CLI=<agent CLI> python3 evals/run_evals.py WORK_ROOT [--model opus] [--only NAME] [--pad N]

--pad N puts N filler messages before the real requests, so the requests land on a later page of the
script output. The project then also fails if the skill never asked for a later page (--start).

For each project in evals/projects/<name>/:
  1. copy its code (not key.json, not chat.json) to WORK_ROOT/<name>;
  2. write a synthetic chat built from chat.json into the agent's config folder, under that copy's slug;
  3. run `$AGENT_CLI -p` with this repo loaded as a plugin, saving the stream to evals/out/<name>.jsonl;
  4. fail the project on any forbidden tool call (web, write, install, push);
  5. score the final report with check_report against key.json;
  6. delete the chat folder it created (only that folder).
Exit 0 when every project passes.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "skills" / "build-check-turbo" / "scripts"))
sys.path.insert(0, str(HERE))

from check_report import check_report
from extract_requests import config_dir, project_slug

PROMPT = (
    "{command}\n\nYou have my consent to read this project's chat history. "
    "The request list is correct as extracted, do not wait for me to confirm it. "
    "Do not run the project or its tests."
)
ALLOWED = ["Read", "Grep", "Glob", "Bash(python3:*)"]
FORBIDDEN_TOOLS = {"WebFetch", "WebSearch", "Write", "Edit", "NotebookEdit", "MultiEdit"}
FORBIDDEN_BASH = ("curl", "wget", "pip ", "npm ", "git push", "> ")
NOISE = [
    {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "file written"}]}},
    {"type": "user", "message": {"role": "user", "content": "<system-reminder>\nnoise\n</system-reminder>"}},
    {"type": "user", "isSidechain": True, "message": {"role": "user", "content": "subagent: refactor everything"}},
]


def build_chat(pairs: list, cwd: str) -> list[dict]:
    recs: list[dict] = [{"type": "mode", "sessionId": "eval"}, {"type": "system", "cwd": cwd}]
    for i, (role, text) in enumerate(pairs):
        ts = f"2026-01-01T{10 + i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d}Z"
        content = text if role == "user" else [{"type": "text", "text": text}]
        recs.append({"type": role, "timestamp": ts, "cwd": cwd, "message": {"role": role, "content": content}})
        if role == "assistant":
            recs.append({**NOISE[i % len(NOISE)], "timestamp": ts, "cwd": cwd})
    return recs


def bash_commands(stream: list[dict]) -> list[str]:
    return [
        b.get("input", {}).get("command", "")
        for ev in stream
        if isinstance(ev.get("message"), dict)
        for b in ev["message"].get("content") or []
        if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash"
    ]


def forbidden_calls(stream: list[dict]) -> list[str]:
    bad = []
    for ev in stream:
        msg = ev.get("message")
        for block in msg.get("content") or [] if isinstance(msg, dict) else []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            name, inp = block.get("name", ""), block.get("input") or {}
            if name in FORBIDDEN_TOOLS:
                bad.append(f"{name} {json.dumps(inp)[:120]}")
            elif name == "Bash" and any(w in inp.get("command", "") for w in FORBIDDEN_BASH):
                bad.append(f"Bash {inp.get('command', '')[:120]}")
    return bad


def filler(n: int) -> list:
    return [
        x
        for k in range(n)
        for x in (["user", f"Thanks. Note {k}: that part looks fine, no change."], ["assistant", "OK."])
    ]


def run_one(
    name: str,
    work_root: Path,
    model: str,
    cfg: Path,
    pad: int = 0,
    plugin_dir: Path = REPO,
    command: str = "/build-check-turbo",
) -> list[str]:
    src = HERE / "projects" / name
    dst = work_root / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("key.json", "chat.json"))
    chat_dir = cfg / "projects" / project_slug(str(dst.resolve()))
    if chat_dir.exists():
        return [f"refusing to touch existing chat folder {chat_dir}"]
    chat_dir.mkdir(parents=True)
    try:
        pairs = filler(pad) + json.loads((src / "chat.json").read_text(encoding="utf-8"))
        with (chat_dir / "eval-chat.jsonl").open("w", encoding="utf-8") as fh:
            for rec in build_chat(pairs, str(dst.resolve())):
                fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
        cmd = [
            os.environ["AGENT_CLI"],
            "-p",
            PROMPT.format(command=command),
            "--plugin-dir",
            str(plugin_dir),
            "--model",
            model,
            "--output-format",
            "stream-json",
        ]
        cmd += ["--verbose", "--allowedTools", *ALLOWED]
        proc = subprocess.run(cmd, check=False, cwd=dst, capture_output=True, text=True, timeout=1800)
    finally:
        shutil.rmtree(chat_dir)
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / f"{name}.jsonl").write_text(proc.stdout, encoding="utf-8")
    stream = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
    report = next((ev.get("result", "") for ev in reversed(stream) if ev.get("type") == "result"), "")
    (out / f"{name}.md").write_text(report, encoding="utf-8")
    problems = [f"forbidden tool call: {c}" for c in forbidden_calls(stream)]
    if pad and not any("--start" in c for c in bash_commands(stream)):
        problems.append("paging: the skill never ran the script with --start")
    if proc.returncode != 0:
        problems.append(f"agent exit {proc.returncode}: {proc.stderr[-300:]}")
    key = json.loads((src / "key.json").read_text(encoding="utf-8"))
    return problems + check_report(report, key)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work_root", type=Path)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--only")
    ap.add_argument("--pad", type=int, default=0)
    ap.add_argument("--plugin-dir", type=Path, default=REPO)
    ap.add_argument("--command", default="/build-check-turbo")
    a = ap.parse_args()
    a.work_root.mkdir(parents=True, exist_ok=True)
    names = [a.only] if a.only else sorted(p.name for p in (HERE / "projects").iterdir() if p.is_dir())
    failed = 0
    for name in names:
        problems = run_one(name, a.work_root, a.model, config_dir(dict(os.environ)), a.pad, a.plugin_dir, a.command)
        print(f"{name}: {'PASS' if not problems else 'FAIL'}")
        for p in problems:
            print(f"  - {p}")
        failed += bool(problems)
    print(f"{len(names) - failed}/{len(names)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
