"""Run the V1 workflow shell against a local remote and a controlled clock."""

import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

WORKFLOW = (Path(__file__).parents[1] / ".github/workflows/predict.yml").read_text()
TARGET = "2026-12-29"
GATE = 1798455600  # 28 December, 11:00 UTC


def _script(step):
    block = WORKFLOW.split(f"      - name: {step}\n", 1)[1].split("      - name:", 1)[0]
    return textwrap.dedent(block.split("run: |\n", 1)[1].split("\n      #", 1)[0])


def _setting(name):
    return re.search(rf'^  {name}: "(.+)"$', WORKFLOW, re.M)[1]


@pytest.mark.parametrize("day,utc_hour", [
    ("2027-03-28", 11), ("2027-03-29", 10),
    ("2027-10-31", 10), ("2027-11-01", 11),
])
def test_guard_uses_previous_berlin_noon(tmp_path, day, utc_hour):
    from datetime import date, datetime, timedelta, timezone

    output = tmp_path / "output"
    env = dict(os.environ, GITHUB_OUTPUT=str(output), RUNNER_TEMP=str(tmp_path),
               GATE_LOCAL=_setting("GATE_LOCAL"), PYTHONPATH=str(Path(__file__).parents[1] / "src"),
               PATH=f"{Path(sys.executable).parent}:{os.environ['PATH']}")
    # Supply the delivery date. The real guard calculates the epoch and checks
    # the repository for an existing seal, whose skip result is immaterial.
    script = f'date() {{ echo {day}; }}\n' + _script("Check whether tomorrow still needs sealing")
    subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, env=env, check=True)
    values = dict(line.split("=", 1) for line in output.read_text().splitlines())
    yesterday = date.fromisoformat(day) - timedelta(days=1)
    assert values["target"] == day
    assert datetime.fromtimestamp(int(values["gate"]), timezone.utc) == datetime(
        yesterday.year, yesterday.month, yesterday.day, utc_hour, tzinfo=timezone.utc
    )


def _git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


@pytest.mark.parametrize("seconds_left,reject,miss,commits,pushes,published,ok", [
    ([121, 121, 1], False, False, 1, 1, True, True),
    ([120], False, False, 0, 0, False, False),        # margin exactly exhausted
    ([-1], False, False, 0, 0, False, False),         # prediction finished too late
    ([130, 120], False, False, 1, 0, False, False),   # commit consumed the margin
    ([150, 130, 119], True, False, 1, 1, False, False),  # rejected, now too late
    ([150, 140, 130, 100], True, False, 1, 2, True, True),
    ([150, 130, 0], False, False, 1, 1, True, False),  # receipt needs review
    ([-60], False, True, 1, 1, True, True),            # misses can still be recorded
])
def test_v1_publication(tmp_path, seconds_left, reject, miss, commits, pushes, published, ok):
    assert 'TARGET: ${{ steps.guard.outputs.target }}' in WORKFLOW.split("- name: Commit")[1]
    assert 'GATE: ${{ steps.guard.outputs.gate }}' in WORKFLOW.split("- name: Commit")[1]
    assert _setting("PUSH_BUFFER_SECONDS") == "120"
    remote, repo = tmp_path / "remote", tmp_path / "repo"
    _git(tmp_path, "init", "--bare", "-b", "main", str(remote))
    _git(tmp_path, "clone", str(remote), str(repo))
    _git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.org",
         "commit", "-m", "base", "--allow-empty")
    _git(repo, "push", "-u", "origin", "main")

    for path in (f"predictions/{TARGET}.json", "predictions/unrelated.json", "results/ledger.jsonl"):
        (repo / path).parent.mkdir(exist_ok=True)
        (repo / path).write_text("{}\n")
    (repo / "clock").write_text("".join(f"{GATE - seconds}\n" for seconds in seconds_left))
    env = dict(os.environ, SEAL_OUTCOME="failure" if miss else "success", RUN_ID="123",
               TARGET=TARGET, GATE=str(GATE), PUSH_BUFFER_SECONDS=_setting("PUSH_BUFFER_SECONDS"),
               REJECT="yes" if reject else "no")
    # Each read advances one timestamp, even inside command substitutions.
    setup = """
        exec 3<clock
        date() { [ "$1" = +%s ] && read -r stamp <&3 && echo "$stamp"; }
        sleep() { :; }
        git() {
          if [ "$1" = push ]; then
            echo push >> attempts
            if [ "$REJECT" = yes ]; then REJECT=no; return 1; fi
          fi
          command git "$@"
        }
    """
    result = subprocess.run(["bash", "-e", "-c", setup + _script("Commit")], cwd=repo,
                            env=env, capture_output=True, text=True)
    assert (result.returncode == 0) == ok, result.stdout + result.stderr
    assert int(_git(repo, "rev-list", "--count", "HEAD")) == commits + 1
    attempts = repo / "attempts"
    assert (len(attempts.read_text().splitlines()) if attempts.exists() else 0) == pushes
    expected = "results/ledger.jsonl" if miss else f"predictions/{TARGET}.json"
    assert _git(remote, "ls-tree", "--name-only", "-r", "HEAD") == (expected if published else "")
    if published and not ok:
        assert "Verify the GitHub receipt time" in result.stdout
    elif not ok:
        assert "record-miss.yml" in result.stdout
