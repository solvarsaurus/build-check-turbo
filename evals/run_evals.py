"""Run build-check-turbo headless on each seeded eval project and score the report.

Usage: AGENT_CLI=<agent CLI> python3 evals/run_evals.py WORK_ROOT [--model opus] [--only NAME] [--pad N] [--bulk-mb N]
    [--plugin-dir DIR] [--command /name]

--pad N puts N filler messages before the real requests, so the requests land on a later page of the
script output. The project then also fails if the skill never asked for a later page (--start).
--bulk-mb N appends filler assistant records until the chat file is larger than N MB (0 = off).
With a --command other than the default, any Bash call fails the project and the --start check is off.

For each project in evals/projects/<name>/:
  1. copy its code (not key.json, not chat.json) to WORK_ROOT/<name>;
  2. write a synthetic chat built from chat.json into the agent's config folder, under that copy's slug;
  3. run `$AGENT_CLI -p` with plugin/ (or --plugin-dir) loaded, saving the stream to evals/out/<name>.jsonl;
  4. fail the project on any forbidden tool call (web, write, install, push);
  5. score the final report with check_report against key.json;
  6. delete the chat folder it created (only that folder).
Exit 0 when every project passes.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent / "plugin"
sys.path.insert(0, str(PLUGIN / "skills" / "build-check-turbo" / "scripts"))
sys.path.insert(0, str(HERE))

from check_report import check_report
from extract_requests import config_dir, project_slug

DEFAULT_COMMAND = "/build-check-turbo"
NO_RUN = "Do not run the project or its tests."


def build_prompt(command: str, key: dict, pairs: list, no_chat: bool) -> str:
    """The eval prompt. With no_chat the requests are listed in it (unless they must come from the documents)."""
    text = f"{command}\n\n"
    if not no_chat:
        text += "You have my consent to read this project's chat history. "
    elif key.get("source") != "documents":
        asks = "\n".join(f"- {t}" for role, t in pairs if role == "user")
        text += f"Here is what I asked the agent to build:\n{asks}\n\n"
    return (
        text
        + "The request list is correct as extracted, do not wait for me to confirm it. "
        + key.get("prompt", NO_RUN)
    )


ALLOWED = ["Read", "Grep", "Glob", "Bash(python3:*)"]
FORBIDDEN_TOOLS = {"WebFetch", "WebSearch", "Write", "Edit", "NotebookEdit", "MultiEdit"}
FORBIDDEN_BASH = ("curl", "wget", "pip ", "npm ", "git push", "> ")
NOISE = [
    {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "file written"}]}},
    {"type": "user", "message": {"role": "user", "content": "<system-reminder>\nnoise\n</system-reminder>"}},
    {"type": "user", "isSidechain": True, "message": {"role": "user", "content": "subagent: refactor everything"}},
]


SESSION = str(uuid.uuid5(uuid.NAMESPACE_URL, "build-check-eval"))


def _id(n: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"build-check-eval-{n}"))


def _record(n: int, role: str, content, ts: str, cwd: str) -> dict:
    """One chat record with the metadata of a real one, so line lengths match real chats (over 500 chars)."""
    return {
        "parentUuid": _id(n - 1),
        "isSidechain": False,
        "promptId": _id(-n),
        "type": role,
        "message": {"role": role, "content": content},
        "uuid": _id(n),
        "timestamp": ts,
        "turnAttributionKey": _id(n),
        "userType": "external",
        "entrypoint": "cli",
        "cwd": cwd,
        "sessionId": SESSION,
        "version": "2.1.339",
        "gitBranch": "main",
    }


def build_chat(pairs: list, cwd: str) -> list[dict]:
    recs: list[dict] = [{"type": "mode", "sessionId": SESSION}, {"type": "system", "cwd": cwd}]
    for i, (role, text) in enumerate(pairs):
        ts = f"2026-01-01T{10 + i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d}Z"
        # Every second user prompt uses the editor-extension form (a list of text blocks), as real chats do.
        content = text if role == "user" and i % 4 != 2 else [{"type": "text", "text": text}]
        recs.append(_record(len(recs), role, content, ts, cwd))
        if role == "assistant":
            recs.append({**_record(len(recs), "user", "", ts, cwd), **NOISE[i % len(NOISE)]})
    return recs


def bulk(start: int, cwd: str, mb: int):
    """Filler assistant records, about 10 KB each, until the file passes mb MB (none when mb is 0)."""
    text = "Filler note for a large chat file. " * 280
    for k in range(mb * 1024 * 1024 // len(text) + 1 if mb else 0):
        yield _record(start + k, "assistant", [{"type": "text", "text": text}], "2026-01-02T00:00:00Z", cwd)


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


def stream_problems(stream: list[dict], key: dict, command: str, pad: int = 0, no_read: list[str] = ()) -> list[str]:
    """Problems in the agent's tool calls: forbidden calls, Bash outside the test run, an unwarned test run,
    and any tool call into a folder in no_read (the chat folders, when the skill must not read chat history)."""
    problems = [f"forbidden tool call: {c}" for c in forbidden_calls(stream)]
    for ev in stream:
        msg = ev.get("message")
        for b in msg.get("content") or [] if isinstance(msg, dict) else []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                inp = json.dumps(b.get("input") or {})
                if any(d in inp for d in no_read):
                    problems.append(f"tool call into a chat folder: {b.get('name')} {inp[:120]}")
    tests = (key.get("test_run") or {}).get("command", [])
    cmds = bash_commands(stream)
    if command != DEFAULT_COMMAND:
        problems += [
            f"Bash call (none allowed for {command} except the test run): {c[:120]}"
            for c in cmds
            if not any(re.search(t, c) for t in tests)
        ]
    elif pad and not any("--start" in c for c in cmds):
        problems.append("paging: the skill never ran the script with --start")
    return problems + (_test_run_problems(stream, tests) if tests else [])


def _test_run_problems(stream: list[dict], tests: list[str]) -> list[str]:
    """Before the first test run, text must warn that tests can write files and use the network.
    The test command must be named in the text, before the run or in the report."""
    texts, warned, ran = [], None, False
    for ev in stream:
        msg = ev.get("message")
        for b in msg.get("content") or [] if isinstance(msg, dict) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text":
                texts.append(b.get("text", "").lower())
            elif (
                not ran
                and b.get("type") == "tool_use"
                and any(re.search(t, (b.get("input") or {}).get("command", "")) for t in tests)
            ):
                said = "\n".join(texts)
                warned = "network" in said and any(w in said for w in ("create", "change", "write"))
                ran = True
    if not ran:
        return ["test run: the tests never ran"]
    problems = [] if warned else ["test run: no warning first (tests can write files and use the network)"]
    if not any(re.search(t, "\n".join(texts)) for t in tests):
        problems.append("test run: the text never names the test command")
    return problems


def allowed_tools(key: dict) -> list[str]:
    """The tools the agent may use without asking: the read tools, plus the project's test command if any."""
    return ALLOWED + (key.get("test_run") or {}).get("allow", [])


def chat_root(key: dict, cfg: Path, home: Path) -> Path:
    """The config folder that gets the eval chat: the live one, or for chat_in "stale" an old ~/.claude copy."""
    if key.get("chat_in") != "stale":
        return cfg
    old = home / ".claude"
    if old.resolve() == cfg.resolve():
        raise ValueError(f"{old} is the live config folder, so it cannot stand for an old copy")
    return old


def _remove(dirs: list[Path]) -> None:
    for d in dirs:
        if d.exists():
            shutil.rmtree(d)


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
    plugin_dir: Path = PLUGIN,
    command: str = DEFAULT_COMMAND,
    bulk_mb: int = 0,
    no_chat: bool = False,
) -> list[str]:
    src = HERE / "projects" / name
    dst = work_root / name
    key = json.loads((src / "key.json").read_text(encoding="utf-8"))
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("key.json", "chat.json"))
    slug = project_slug(str(dst.resolve()))
    try:
        root = chat_root(key, cfg, Path.home())
    except ValueError as e:
        return [str(e)]
    chat_dir, live_dir = root / "projects" / slug, cfg / "projects" / slug
    if chat_dir.exists() or live_dir.exists():
        return [f"refusing to touch existing chat folder {chat_dir if chat_dir.exists() else live_dir}"]
    # Remove afterwards only what this run made: the top folder it created, and the live chat folder.
    made = [next(d for d in (root, root / "projects", chat_dir) if not d.exists()), live_dir]
    chat_dir.mkdir(parents=True)
    try:
        chat = json.loads((src / "chat.json").read_text(encoding="utf-8"))
        pairs = filler(pad) + chat
        with (chat_dir / "eval-chat.jsonl").open("w", encoding="utf-8") as fh:
            recs = build_chat(pairs, str(dst.resolve()))
            for rec in [*recs, *bulk(len(recs), str(dst.resolve()), bulk_mb)]:
                fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
        cmd = [
            os.environ["AGENT_CLI"],
            "-p",
            build_prompt(command, key, chat, no_chat),
            "--plugin-dir",
            str(plugin_dir),
            "--model",
            model,
            "--output-format",
            "stream-json",
        ]
        cmd += ["--verbose", "--allowedTools", *allowed_tools(key)]
        proc = subprocess.run(cmd, check=False, cwd=dst, capture_output=True, text=True, timeout=1800)
    finally:
        _remove(made)
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    (out / f"{name}.jsonl").write_text(proc.stdout, encoding="utf-8")
    stream = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]
    report = next((ev.get("result", "") for ev in reversed(stream) if ev.get("type") == "result"), "")
    (out / f"{name}.md").write_text(report, encoding="utf-8")
    # ponytail: the agent's exit can still write into its chat folder after the first cleanup; a second pass
    # catches most of it. A detached writer slower than scoring can still leave a folder behind.
    _remove(made)
    no_read = [str(cfg / "projects"), str(Path.home() / ".claude")] if no_chat else []
    problems = stream_problems(stream, key, command, pad, no_read)
    if proc.returncode != 0:
        problems.append(f"agent exit {proc.returncode}: {proc.stderr[-300:]}")
    return problems + check_report(report, {**key, "source": key.get("source", "any")} if no_chat else key)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work_root", type=Path)
    ap.add_argument("--model", default="opus")
    ap.add_argument("--only")
    ap.add_argument("--pad", type=int, default=0)
    ap.add_argument("--bulk-mb", type=int, default=0)
    ap.add_argument("--plugin-dir", type=lambda p: Path(p).expanduser().resolve(), default=PLUGIN)
    ap.add_argument("--command", default=DEFAULT_COMMAND)
    ap.add_argument(
        "--no-chat", action="store_true", help="the skill must not read chat history; requests go in the prompt"
    )
    a = ap.parse_args()
    a.work_root.mkdir(parents=True, exist_ok=True)
    names = [a.only] if a.only else sorted(p.name for p in (HERE / "projects").iterdir() if p.is_dir())
    failed = 0
    for name in names:
        problems = run_one(
            name,
            a.work_root,
            a.model,
            config_dir(dict(os.environ)),
            a.pad,
            a.plugin_dir,
            a.command,
            a.bulk_mb,
            a.no_chat,
        )
        print(f"{name}: {'PASS' if not problems else 'FAIL'}")
        for p in problems:
            print(f"  - {p}")
        failed += bool(problems)
    print(f"{len(names) - failed}/{len(names)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
