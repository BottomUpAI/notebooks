import importlib
from pathlib import Path

import pytest


@pytest.fixture
def fresh(monkeypatch):
    """paths, re-read under the environment the test sets; restored afterward."""
    import paths

    def load(**env):
        for name in ("BOOT_CAMP_HOME", "BOTTOMUPLABS_NOTEBOOKS"):
            monkeypatch.delenv(name, raising=False)
        for name, value in env.items():
            monkeypatch.setenv(name, str(value))
        return importlib.reload(paths)

    yield load
    monkeypatch.undo()
    importlib.reload(paths)


def test_private_follows_the_environment(fresh, tmp_path):
    paths = fresh(BOOT_CAMP_HOME=tmp_path)
    assert paths.PRIVATE == tmp_path
    assert paths.drill_log() == tmp_path / "drill" / "card-times.jsonl"
    assert paths.env_file() == tmp_path / ".env"
    assert paths.day_file_root() == tmp_path


def test_private_default(fresh):
    assert fresh().PRIVATE == Path.home() / "Projects" / "ndouglas" / "boot-camp"


def test_notebook_roots_has_no_duplicates(fresh):
    paths = fresh()
    assert paths.notebook_roots() == (paths.REPO, paths.LABS) or paths.REPO == paths.LABS
    paths = fresh(BOTTOMUPLABS_NOTEBOOKS=paths.REPO)
    assert paths.notebook_roots() == (paths.REPO,)


def test_the_attempts_log_is_private(fresh, tmp_path):
    paths = fresh(BOOT_CAMP_HOME=tmp_path)
    assert paths.attempts_log() == tmp_path / "drill" / "whole-problems.jsonl"


def test_the_skips_and_check_run_logs_are_private(fresh, tmp_path):
    paths = fresh(BOOT_CAMP_HOME=tmp_path)
    assert paths.skips_log() == tmp_path / "drill" / "skips.jsonl"
    assert paths.check_runs_log() == tmp_path / "drill" / "check-runs.jsonl"
