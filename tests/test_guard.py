"""The checks against git, and the script that saves a run, tried on a small copy of the repository with its own remote."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import utc
from test_ledger import final, made

from nbaengine import config, guard
from nbaengine.ledger import Ledger, LedgerError

GIT_BASH = Path("C:/Program Files/Git/bin/bash.exe")
BASH = str(GIT_BASH) if GIT_BASH.exists() else shutil.which("bash") if os.name != "nt" else None
FAR = "2099-12-30T00:00:00Z"


def git(where, *args):
    done = subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@t", *args], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def commit(where, note):
    git(where, "add", "-A")
    git(where, "commit", "-qm", note)
    return git(where, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    here = tmp_path / "here"
    for name in ("src", "results", ".github"):
        shutil.copytree(config.ROOT / name, here / name, ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "live.json"))
    for name in ("RESULTS.md", ".gitattributes", ".gitignore"):
        shutil.copy(config.ROOT / name, here / name)
    git(tmp_path, "init", "-q", "-b", "main", str(here))
    git(here, "config", "user.name", "t")
    git(here, "config", "user.email", "t@t")
    commit(here, "Start")
    git(tmp_path, "clone", "-q", "--bare", str(here), "remote.git")
    git(here, "remote", "add", "origin", str(tmp_path / "remote.git"))
    git(here, "fetch", "-q")
    return here


def post(repo, p="0.6000", tip=FAR, game=1, now="2026-12-29T07:20:00"):
    book = Ledger(repo / "live")
    book.begin(utc("2026-12-29T07:20:00"))
    book.publish(utc(now), [made(p, game=game, tip=tip)])
    return book


def save(repo):
    env = {**os.environ, "PYTHONPATH": str(repo / "src"), "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}", "PAUSE": "0", "PYTHONDONTWRITEBYTECODE": "1", "GITHUB_OUTPUT": str(repo.parent / "output")}
    return subprocess.run([BASH, ".github/save.sh"], cwd=repo, env=env, capture_output=True, text=True, check=False)


# ------------------------------------------------------------------------------- against an earlier commit
def test_a_ledger_that_only_grew_passes(repo):
    post(repo)
    first = commit(repo, "One")
    post(repo, "0.6100", now="2026-12-29T13:00:00")
    assert guard.only_added(first, repo) == 3                          # forecasts, lineups, start
    assert guard.only_added(guard.NOTHING, repo) == 0


def test_a_ledger_rewritten_with_fresh_hashes_is_caught(repo):
    post(repo)
    first = commit(repo, "One")
    shutil.rmtree(repo / "live")
    post(repo, "0.9900").verify()                                      # its own hashes all match
    with pytest.raises(LedgerError, match="changed or removed"):
        guard.only_added(first, repo)
    shutil.rmtree(repo / "live")
    with pytest.raises(LedgerError, match="changed or removed"):
        guard.only_added(first, repo)


def test_a_changed_score_is_caught(repo):
    post(repo).add_results(utc("2099-12-31T07:00:00"), [final(tip=FAR)])
    first = commit(repo, "One")
    path = repo / "live" / "results.csv"
    path.write_bytes(path.read_bytes().replace(b",110,", b",111,"))
    with pytest.raises(LedgerError, match="results.csv"):
        guard.only_added(first, repo)


def test_a_history_that_lost_the_last_commit_is_caught(repo):
    with pytest.raises(LedgerError, match="isn't in the history"):
        guard.only_added("1" * 40, repo)


def test_a_forecast_that_would_go_public_after_tip_is_stopped(repo):
    post(repo, game=1, tip="2026-12-30T00:00:00Z")
    first = commit(repo, "One")
    post(repo, game=2, tip="2026-12-29T22:00:00Z", now="2026-12-29T21:45:00")
    assert guard.before_tip(first, utc("2026-12-29T21:55:00"), repo) == 1
    with pytest.raises(LedgerError, match="about to start"):
        guard.before_tip(first, utc("2026-12-29T21:59:30"), repo)
    second = commit(repo, "Two")
    assert guard.before_tip(second, utc("2026-12-30T05:00:00"), repo) == 0      # already public


# ------------------------------------------------------------------------------- saving a run
@pytest.mark.skipif(BASH is None, reason="needs bash")
def test_a_run_is_saved_even_when_main_moved_on(repo, tmp_path):
    post(repo)
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(tmp_path / "remote.git"), str(other))
    for name in ("results/study.json", "RESULTS.md"):                  # a new study lands while the job is running
        text = (other / name).read_text(encoding="utf-8")
        (other / name).write_text(text.replace("Elo and rest", "Elo and rest days"), encoding="utf-8", newline="\n")
    commit(other, "New study")
    git(other, "push", "-q", "origin", "main")
    done = save(repo)
    assert done.returncode == 0, done.stdout + done.stderr
    git(other, "pull", "-q")
    assert (other / "live" / "forecasts.csv").read_bytes() == (repo / "live" / "forecasts.csv").read_bytes()
    text = (other / "RESULTS.md").read_text(encoding="utf-8")
    assert "Elo and rest days" in text and "live.published" in text
    assert (repo.parent / "output").read_text(encoding="utf-8") == f"commit={git(other, 'rev-parse', 'HEAD')}\n"
    assert git(other, "rev-list", "--count", "HEAD") == "3"


@pytest.mark.skipif(BASH is None, reason="needs bash")
def test_a_run_that_took_too_long_saves_nothing(repo, tmp_path):
    book = Ledger(repo / "live")
    book.begin(utc("2026-11-01T07:20:00"))
    book.publish(utc("2026-11-01T07:20:00"), [made(tip="2026-11-01T22:00:00Z", date="2026-11-01")])      # that tip is long gone by the real clock
    done = save(repo)
    assert done.returncode == 1 and "about to start, or has" in done.stderr
    assert git(tmp_path / "remote.git", "rev-list", "--count", "main") == "1"


@pytest.mark.skipif(BASH is None, reason="needs bash")
def test_a_push_that_keeps_failing_ends_in_an_error(repo, tmp_path):
    post(repo)
    hook = tmp_path / "remote.git" / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    hook.chmod(0o755)
    done = save(repo)
    assert done.returncode == 1 and "four tries" in done.stderr
    hook.unlink()
    done = save_again(repo)
    assert done.returncode == 0, done.stderr


def save_again(repo):
    """The next run checks out main fresh, so the unsaved commit is gone."""
    git(repo, "reset", "-q", "--hard", "origin/main")
    post(repo)
    return save(repo)
