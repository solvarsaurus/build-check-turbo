import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "build-check" / "scripts"))

from extract_requests import extract, is_inside, main, project_slug, prompt_text


def user(content, cwd="/p", ts="2026-01-01T00:00:00Z", **extra):
    return {"type": "user", "timestamp": ts, "cwd": str(cwd), "message": {"role": "user", "content": content}, **extra}


def write_session(cfg: Path, project: Path, name: str, records: list, folder: str = "") -> Path:
    d = cfg / "projects" / (folder or project_slug(str(project)))
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{name}.jsonl"
    with f.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))
            fh.write("\n")
    return f


def head(cwd) -> list:
    """The first lines of a real session: records without cwd, then one with it."""
    return [{"type": "mode", "sessionId": "s"}, {"type": "attachment"}, {"type": "system", "cwd": str(cwd)}]


def texts(project: Path, cfg: Path) -> list:
    return [r["text"] for r in extract(project, cfg)[0]]


def test_slug():
    assert project_slug("/home/a/My App.v2") == "-home-a-My-App-v2"


def test_string_prompt_kept():
    assert prompt_text(user("add a login page")) == "add a login page"


def test_text_blocks_kept_tool_result_dropped():
    assert prompt_text(user([{"type": "text", "text": "make it blue"}, {"type": "image"}])) == "make it blue"
    assert prompt_text(user([{"type": "tool_result", "content": "x"}])) is None


def test_flags_dropped():
    for f in ("isMeta", "isSidechain", "isCompactSummary", "isVisibleInTranscriptOnly"):
        assert prompt_text({**user("x"), f: True}) is None


def test_not_user_type_dropped():
    assert prompt_text({**user("x"), "type": "assistant"}) is None


def test_system_reminder_stripped():
    assert prompt_text(user("<system-reminder>\nr\n</system-reminder>fix the cart")) == "fix the cart"


def test_wrappers_dropped():
    for t in ("<task-notification>x", "<local-command-stdout>x", "<local-command-caveat>x", "<local-command-stderr>x"):
        assert prompt_text(user(t)) is None


def test_slash_command_args_kept():
    t = (
        "<command-message>build-check</command-message>\n<command-name>/build-check</command-name>\n"
        "<command-args>check the login page</command-args>"
    )
    assert prompt_text(user(t)) == "check the login page"
    assert prompt_text(user(t.replace("check the login page", ""))) is None


def test_extract_orders_by_time_and_keeps_pasted_text_whole(tmp_path):
    p, cfg = tmp_path / "app", tmp_path / "cfg"
    p.mkdir()
    big = "x" * 50_000
    write_session(
        cfg, p, "a", head(p) + [user("third", p, "2026-01-03T00:00:00Z"), user(big, p, "2026-01-01T00:00:00Z")]
    )
    write_session(cfg, p, "b", head(p) + [user("second", p, "2026-01-02T00:00:00Z")])
    out = texts(p, cfg)
    assert out == [big, "second", "third"]
    assert len(out[0]) == 50_000


def test_subfolder_session_kept(tmp_path):
    p, cfg = tmp_path / "app", tmp_path / "cfg"
    (p / "web").mkdir(parents=True)
    write_session(
        cfg, p, "a", head(p / "web") + [user("style the header", p / "web")], folder=project_slug(str(p / "web"))
    )
    assert texts(p, cfg) == ["style the header"]


def test_sibling_project_never_read(tmp_path):
    p, sib, cfg = tmp_path / "app", tmp_path / "app-web", tmp_path / "cfg"
    p.mkdir()
    sib.mkdir()
    write_session(cfg, sib, "a", head(sib) + ["not json", user("sibling secret", sib)])
    found, counts = extract(p, cfg)
    assert found == []
    assert counts["malformed"] == 0


def test_subagent_folder_ignored(tmp_path):
    p, cfg = tmp_path / "app", tmp_path / "cfg"
    p.mkdir()
    write_session(cfg, p, "a", head(p) + [user("real request", p)])
    write_session(cfg, p, "agent", head(p) + [user("subagent brief", p)], folder=project_slug(str(p)) + "/a/subagents")
    assert texts(p, cfg) == ["real request"]


def test_malformed_and_unknown_counted(tmp_path, capsys):
    p, cfg = tmp_path / "app", tmp_path / "cfg"
    p.mkdir()
    write_session(cfg, p, "a", head(p) + ["{bad", {"type": "mystery"}, user("ok", p)])
    found, counts = extract(p, cfg)
    assert [r["text"] for r in found] == ["ok"]
    assert counts["malformed"] == 1
    assert counts["skipped"] == 1
    assert main([str(p), "--config-dir", str(cfg)]) == 0
    assert "malformed=1 skipped=1" in capsys.readouterr().err


@pytest.mark.skipif(os.name == "nt", reason="symlinks need admin on Windows")
def test_symlinked_project(tmp_path):
    real, link, cfg = tmp_path / "real", tmp_path / "link", tmp_path / "cfg"
    real.mkdir()
    link.symlink_to(real)
    # recorded through the link, asked through the link
    write_session(cfg, link, "a", head(link) + [user("via link", link)])
    assert texts(link, cfg) == ["via link"]
    # recorded at the real path, asked through the link (the slug of the resolved path is searched too).
    # The reverse (asked by real path, recorded via an unknown link) cannot be found without opening every
    # project's files, which the safety promise forbids.
    cfg2 = tmp_path / "cfg2"
    write_session(cfg2, real, "a", head(real) + [user("via real", real)])
    assert texts(link, cfg2) == ["via real"]


def test_spaces_dots_non_ascii_path(tmp_path):
    p, cfg = tmp_path / "Meu Projeto" / "app.v2", tmp_path / "cfg"
    p.mkdir(parents=True)
    write_session(cfg, p, "a", head(p) + [user("botão azul", p)])
    assert texts(p, cfg) == ["botão azul"]


def test_exit_codes(tmp_path, capsys):
    cfg = tmp_path / "cfg"
    assert main([str(tmp_path / "missing"), "--config-dir", str(cfg)]) == 2
    p = tmp_path / "app"
    p.mkdir()
    assert main([str(p), "--config-dir", str(cfg)]) == 1
    write_session(cfg, p, "a", head(p) + [user("hi", p)])
    capsys.readouterr()
    assert main([str(p), "--config-dir", str(cfg)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out == [{"session": "a", "timestamp": "2026-01-01T00:00:00Z", "text": "hi"}]


@pytest.mark.skipif(os.name != "nt", reason="Windows only")
def test_windows_case_insensitive(tmp_path):
    p = tmp_path / "App"
    (p / "web").mkdir(parents=True)
    assert is_inside(str(p / "web").upper(), Path(str(p).lower()))
