import os

import claude_client as cc


def test_grader_error_is_an_exception():
    assert issubclass(cc.GraderError, Exception)


def test_has_key_follows_the_environment_when_no_dotenv_supplies_one(tmp_path, monkeypatch):
    monkeypatch.setattr(cc, "DOTENV", tmp_path / "missing.env")
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    assert not cc.has_key()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    assert cc.has_key()


def test_has_key_reads_dotenv(tmp_path, monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    env = tmp_path / "k.env"
    env.write_text("ANTHROPIC_API_KEY=x\n")
    monkeypatch.setattr(cc, "DOTENV", env)
    assert cc.has_key()


def test_dotenv_fills_a_missing_key_only(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# comment\nANTHROPIC_API_KEY="from-file"\nOTHER=x\n')
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("OTHER", "from-shell")
    cc.load_dotenv(env)
    assert os.environ["ANTHROPIC_API_KEY"] == "from-file"
    assert os.environ["OTHER"] == "from-shell"


def test_the_key_file_is_the_private_one(monkeypatch, tmp_path):
    """The key is read from the private folder, never from the repository the tools sit in."""
    import importlib

    import paths
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    private = tmp_path / "private"
    private.mkdir()
    (private / ".env").write_text("ANTHROPIC_API_KEY=k\n")
    monkeypatch.setenv("BOOT_CAMP_HOME", str(private))
    try:
        importlib.reload(paths)
        assert importlib.reload(cc).DOTENV == private / ".env" and cc.DOTENV.parent != paths.REPO
        assert cc.has_key()
    finally:
        monkeypatch.undo()
        importlib.reload(paths)
        importlib.reload(cc)
