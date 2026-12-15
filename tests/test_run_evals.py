import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))

from run_evals import build_chat


def test_eval_chat_has_user_prompts_in_terminal_and_editor_forms():
    pairs = [["user", "Add a login page."], ["assistant", "Done."], ["user", "Add a logout button."]]
    prompts = [r["message"]["content"] for r in build_chat(pairs, "/w") if r.get("message", {}).get("role") == "user"]
    assert "Add a login page." in prompts
    assert [{"type": "text", "text": "Add a logout button."}] in prompts
