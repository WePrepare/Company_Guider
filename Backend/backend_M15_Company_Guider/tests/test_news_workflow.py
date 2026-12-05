"""The read token for the private platform repos reaches the install step only."""

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "news.yml"
SECRET = "secrets.WEPREPARE_READ_TOKEN"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _step(name: str) -> str:
    return _text().split(f"- name: {name}\n", 1)[1].split("\n      - ", 1)[0]


def test_the_token_is_named_once_and_in_the_install_step():
    assert _text().count(SECRET) == 1
    assert SECRET in _step("Install the backend")


def test_the_token_is_never_written_to_git_config():
    assert "git config --global" not in _text()
    assert "persist-credentials: false" in _text()
