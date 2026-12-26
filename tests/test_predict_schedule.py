"""Tests for the predict schedule.

The seal window is a tuning knob sitting directly on the integrity path, and
the temptation whenever the scheduling queue misbehaves is to drag it earlier
until the misses stop. That trade is real but bounded, and docs/seal-timing.md
sets out what it costs. These tests hold the bounds so the reasoning survives
the next bad week.

Parsing is done with :mod:`re` rather than a YAML library: the workflow is not
a project dependency, and adding one to test it would be a poor bargain.
"""

from __future__ import annotations

import re
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from de_power_live import AUCTION_CLOSE_LOCAL_HOUR, MARKET_TZ
from de_power_live.dataset import SEAL_LOCAL_HOUR
from de_power_live.seal_wait import TOO_EARLY, decide

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
# Every test below runs against both seal workflows. predict-v2.yml is derived
# from predict.yml and must keep every property these tests hold.
SEAL_WORKFLOWS = ("predict.yml", "predict-v2.yml")
PREDICT_WORKFLOW = WORKFLOWS / "predict.yml"
SEAL_TIMING_DOC = REPO_ROOT / "docs" / "seal-timing.md"

WINDOW_RE = re.compile(r'SEAL_WINDOW_LOCAL:\s*"(\d{1,2}):(\d{2})"')
CRON_RE = re.compile(r'cron:\s*"(\S+)\s+(\S+)\s+\S+\s+\S+\s+\S+"')
TIMEOUT_RE = re.compile(r"timeout-minutes:\s*(\d+)")
MAX_WAIT_RE = re.compile(r'MAX_WAIT_MINUTES:\s*"(\d+)"')
LAST_CRON_RE = re.compile(r'LAST_SCHEDULED_CRON:\s*"(\S+)\s+(\S+)\s+\S+\s+\S+\s+\S+"')
GATE_RE = re.compile(r'GATE_LOCAL:\s*"(\d{1,2}):(\d{2})"')
INPUT_RE = re.compile(r"^      (\w+):$", re.MULTILINE)

# Europe/Berlin is UTC+1 in winter and UTC+2 in summer. Both must hold: a cron
# that only works in one of them fails silently for half the year, and the half
# it fails in is the half with the tighter gate.
BERLIN_UTC_OFFSETS = (1, 2)

# Lower bound on the seal window. Open-Meteo's 00Z run lands around 03:00-04:00
# UTC; sealing before it serves the previous evening's weather for no gain.
EARLIEST_DEFENSIBLE_WINDOW = 6.0

# Upper bound on the distance from the training cutoff. See docs/seal-timing.md.
MAX_GAP_FROM_TRAINING_CUTOFF = 4.0

# Slack for checkout, pip install and the seal itself, on top of the sleep.
JOB_OVERHEAD_MINUTES = 20

# The earliest cron exists to survive a slow queue. This is the uniform delay
# the schedule must absorb, in both seasons, with the gate-margin alarm's 90
# minutes still in hand. The 2026-08-27..09-03 delays ran from 4h30 to 12h.
QUEUE_DELAY_TO_ABSORB_HOURS = 9.0
MARGIN_TO_KEEP_MINUTES = 90


@pytest.fixture(autouse=True, params=SEAL_WORKFLOWS)
def _each_seal_workflow(request, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "PREDICT_WORKFLOW", WORKFLOWS / request.param)


def _workflow() -> str:
    return PREDICT_WORKFLOW.read_text(encoding="utf-8")


def seal_window_local_hours() -> float:
    match = WINDOW_RE.search(_workflow())
    assert match, "predict.yml no longer declares SEAL_WINDOW_LOCAL"
    return int(match.group(1)) + int(match.group(2)) / 60.0


def crons() -> list[tuple[int, int]]:
    """Every scheduled cron as (minute, hour), in UTC, as written."""
    found = [(int(m), int(h)) for m, h in CRON_RE.findall(_workflow())]
    assert found, "predict.yml no longer declares a cron schedule"
    return found


def local_start_hours(cron: tuple[int, int], offset: int) -> float:
    """Local wall-clock hour a punctual run starts at, counted from midnight."""
    minute, hour = cron
    return (hour + offset) % 24 + minute / 60.0


def last_cron() -> tuple[int, int]:
    """The cron that starts latest in the local morning."""
    return max(crons(), key=lambda cron: local_start_hours(cron, min(BERLIN_UTC_OFFSETS)))


def max_wait_minutes() -> int:
    match = MAX_WAIT_RE.search(_workflow())
    assert match, "predict.yml no longer declares MAX_WAIT_MINUTES"
    return int(match.group(1))


# ---- The window itself --------------------------------------------------


def test_seal_window_leaves_real_margin_before_the_gate():
    """Two hours is the floor. Below that a stall inside the job is fatal."""
    margin = AUCTION_CLOSE_LOCAL_HOUR - seal_window_local_hours()
    assert margin >= 2.0, f"only {margin:.2f}h of margin between seal window and gate"


def test_seal_window_stays_near_the_training_cutoff():
    """The frozen model was fit at SEAL_LOCAL_HOUR.

    build_features derives the three *_actual_mean_pre_cutoff columns from a 24h
    window closing at the cutoff, so a live seal far from the training hour
    feeds the model an input distribution it was never fit on. Price features
    are immune - they filter on delivery day, not timestamp - but these are not.

    The bound is containment, not a proof of safety. docs/seal-timing.md says so
    explicitly, and this test exists to keep the gap inside it.
    """
    gap = SEAL_LOCAL_HOUR - seal_window_local_hours()
    assert gap >= 0, (
        f"seal window is {-gap:.2f}h later than the training cutoff, "
        "which moves it toward the gate for no benefit"
    )
    assert gap <= MAX_GAP_FROM_TRAINING_CUTOFF, (
        f"seal window is {gap:.2f}h from the {SEAL_LOCAL_HOUR}:00 training cutoff, "
        f"beyond the {MAX_GAP_FROM_TRAINING_CUTOFF:.0f}h bound in docs/seal-timing.md"
    )


def test_seal_window_is_late_enough_for_the_00z_weather_run():
    """Open-Meteo is the only forward driver PREREGISTRATION.md section 2 allows."""
    assert seal_window_local_hours() >= EARLIEST_DEFENSIBLE_WINDOW


def test_the_trade_off_is_documented():
    """The bound above is only defensible if the reasoning is written down."""
    assert SEAL_TIMING_DOC.exists(), "docs/seal-timing.md is missing"
    text = SEAL_TIMING_DOC.read_text(encoding="utf-8")
    assert "SEAL_LOCAL_HOUR" in text
    assert "_actual_mean_pre_cutoff" in text


# ---- The cron, in both halves of the year -------------------------------


def test_every_cron_starts_between_local_midnight_and_the_window():
    """Checked in both halves of the year, for every cron.

    After local midnight, because the workflow computes the delivery day as
    "tomorrow" at the moment the run starts: a run that could start the evening
    before would aim at a day whose gate has already closed. Before the window,
    because a cron that fires after it never sleeps and seals at whatever hour
    the queue happens to deliver. Testing only UTC+1 would let a cron pass in
    winter and break either rule in summer.
    """
    window = seal_window_local_hours()
    for cron in crons():
        minute, hour = cron
        for offset in BERLIN_UTC_OFFSETS:
            # A UTC evening cron is only acceptable if it has already crossed
            # local midnight; one in the UTC morning must not have wrapped.
            crossed_midnight = hour + offset >= 24
            assert crossed_midnight or hour < 12, (
                f"cron {hour:02d}:{minute:02d} UTC starts the evening before at UTC+{offset}"
            )
            start_local = local_start_hours(cron, offset)
            assert start_local < window, (
                f"at UTC+{offset} cron {hour:02d}:{minute:02d} UTC starts {start_local:.2f} "
                f"local, after the {window:.2f} seal window; it would never sleep"
            )


def test_the_longest_permitted_sleep_fits_in_the_job_timeout():
    """A sleep that outruns timeout-minutes turns a patient run into a cancelled
    one, which is a miss with extra steps."""
    timeout = TIMEOUT_RE.search(_workflow())
    assert timeout, "predict.yml no longer declares timeout-minutes"
    timeout_minutes = int(timeout.group(1))

    assert max_wait_minutes() + JOB_OVERHEAD_MINUTES <= timeout_minutes, (
        f"a {max_wait_minutes()} min sleep plus overhead exceeds the "
        f"{timeout_minutes} min timeout"
    )
    # GitHub cancels any job past six hours regardless of what is declared.
    assert timeout_minutes < 360


def test_the_last_cron_is_never_too_early():
    """Winter is the binding case: the earliest local start, the longest sleep.

    Earlier crons may step aside as too early, but only because a later one is
    coming. If the last cron could also be too early, a punctual queue would
    seal nothing at all.
    """
    window = seal_window_local_hours()
    for offset in BERLIN_UTC_OFFSETS:
        sleep = (window - local_start_hours(last_cron(), offset)) * 60.0
        assert 0 < sleep <= max_wait_minutes(), (
            f"at UTC+{offset} a punctual last cron would need to sleep {sleep:.0f} min, "
            f"beyond the {max_wait_minutes()} min a job may wait"
        )


def test_the_declared_last_cron_is_the_last_cron():
    """LAST_SCHEDULED_CRON selects the final cron for each workflow.

    In v1, if it named a cron outside the schedule, no scheduled run would ever
    match it, and a day on which every attempt failed before the gate would
    leave the record without a MISSED row. If it named an earlier cron, that
    run would write the day off while later attempts were still queued.
    """
    match = LAST_CRON_RE.search(_workflow())
    assert match, "predict.yml no longer declares LAST_SCHEDULED_CRON"
    declared = (int(match.group(1)), int(match.group(2)))
    assert declared in crons()
    for offset in BERLIN_UTC_OFFSETS:
        latest = max(crons(), key=lambda cron: local_start_hours(cron, offset))
        assert declared == latest, f"at UTC+{offset} the last cron is {latest}, not {declared}"


def test_every_cron_is_off_the_hour():
    """On-the-hour crons sit in the most contended slot on the platform."""
    for minute, _ in crons():
        assert minute != 0


def _seal_margin_minutes(delay_hours: float, day: date) -> float | None:
    """Margin to the gate if every cron is queued for ``delay_hours``.

    Replays the schedule through seal_wait.decide for the seal morning ``day``:
    runs start in cron order, the first one that is not too early seals at the
    later of its start and the window, and the rest are no-ops. Returns None
    if no run seals before the gate.
    """
    market = ZoneInfo(MARKET_TZ)
    gate = datetime.combine(day, time(AUCTION_CLOSE_LOCAL_HOUR), tzinfo=market).astimezone(
        timezone.utc
    )
    window_text = WINDOW_RE.search(_workflow())
    window = f"{int(window_text.group(1)):02d}:{window_text.group(2)}"

    starts = []
    for minute, hour in crons():
        # A cron in the UTC evening fires on the previous UTC date.
        fire_day = day - timedelta(days=1) if hour >= 12 else day
        fired = datetime.combine(fire_day, time(hour, minute), tzinfo=timezone.utc)
        starts.append(fired + timedelta(hours=delay_hours))

    for start in sorted(starts):
        decision = decide(start, window, max_wait_minutes())
        if decision.action == TOO_EARLY:
            continue
        sealed_at = max(start, decision.window_utc)
        if sealed_at >= gate:
            return None
        return (gate - sealed_at).total_seconds() / 60.0
    return None


def test_the_schedule_absorbs_a_slow_queue_in_both_seasons():
    """The reason there is more than one cron.

    With the single 02:12 UTC cron, the 7h30 delay seen on 2026-11-09 left 76
    minutes. The schedule must seal with the alarm margin intact for every
    uniform delay from none up to QUEUE_DELAY_TO_ABSORB_HOURS, winter and
    summer, including the punctual case where the early crons step aside.
    """
    for day in (date(2026, 12, 1), date(2027, 7, 1)):
        delay = 0.0
        while delay <= QUEUE_DELAY_TO_ABSORB_HOURS:
            margin = _seal_margin_minutes(delay, day)
            assert margin is not None, f"{day}: no run seals with a {delay:.2f}h queue delay"
            assert margin >= MARGIN_TO_KEEP_MINUTES, (
                f"{day}: a {delay:.2f}h queue delay leaves only {margin:.0f} min"
            )
            delay += 0.25


def test_a_punctual_queue_seals_at_the_window():
    """The early crons must cost nothing when the queue behaves."""
    window = seal_window_local_hours()
    expected = (AUCTION_CLOSE_LOCAL_HOUR - window) * 60.0
    for day in (date(2026, 12, 1), date(2027, 7, 1)):
        assert _seal_margin_minutes(0.0, day) == expected


# ---- Inputs and guards --------------------------------------------------


def test_skip_wait_is_actually_wired_into_the_wait():
    """A declared-but-unread input is worse than none: it looks like a control."""
    workflow = _workflow()
    assert "skip_wait:" in workflow, "skip_wait input was removed but is still referenced"
    assert "github.event.inputs.skip_wait != 'true'" in workflow, (
        "skip_wait is declared but the wait step does not consult it, so manual "
        "runs always skip the wait regardless of what is passed"
    )


def test_every_declared_dispatch_input_is_referenced():
    """Generalises the bug above: an input nothing reads is a dead control."""
    workflow = _workflow()
    dispatch = workflow.split("workflow_dispatch:", 1)
    assert len(dispatch) == 2, "predict.yml no longer declares workflow_dispatch"
    body = dispatch[1].split("permissions:", 1)[0]
    declared = set(INPUT_RE.findall(body))
    assert declared, "no workflow_dispatch inputs found; adjust the parser"
    for name in declared:
        assert f"inputs.{name}" in workflow, f"input {name!r} is declared but never read"


def test_scheduled_runs_still_wait():
    """The wait must not be conditioned on the event being a dispatch.

    github.event.inputs is null on a schedule, so the comparison against 'true'
    is false and the wait runs. Pinned here because the obvious change when
    someone next reads that condition is to add an event_name check that
    accidentally excludes the only case that matters.
    """
    assert "github.event_name == 'schedule'" not in _workflow()


def test_the_guard_validates_rather_than_stats_the_file():
    """A filename is not a seal. The guard must parse before it skips."""
    workflow = _workflow()
    assert "de_power_live.seal_guard" in workflow
    assert 'predictions/$TARGET.json"' not in workflow, (
        "guard is back to testing for file existence, which treats a truncated "
        "or mismatched file as a successful seal"
    )
    # Without pipefail the guard's non-zero exit is masked by tee.
    assert "set -o pipefail" in workflow


def test_predict_is_invoked_without_a_date_override():
    """--date would let a run seal a day other than tomorrow. It has no place here."""
    workflow = _workflow()
    assert re.search(r"python -m de_power_live\.(v2\.)?predict\b", workflow)
    assert "--date" not in workflow


def test_the_workflow_reads_the_verdict_the_guard_actually_emits():
    """A contract test across the YAML/Python boundary.

    The workflow greps seal_guard's stdout for the verdict and feeds it to
    GITHUB_OUTPUT. Nothing else checks that the pattern it greps for still
    matches what the module prints, and a silent mismatch here would leave
    steps.guard.outputs.skip empty - which is neither 'true' nor 'false', so
    every downstream step would skip and the job would go green having done
    nothing at all.
    """
    workflow = _workflow()
    pattern = re.search(r"grep -E '([^']+)'", workflow)
    assert pattern, "the guard step no longer greps a verdict out of seal_guard"
    verdict = re.compile(pattern.group(1).strip("^$"))
    assert verdict.fullmatch("skip=true")
    assert verdict.fullmatch("skip=false")
    assert not verdict.fullmatch("skip=maybe")


def test_the_proceed_case_is_still_reachable():
    """A guard that could never say 'proceed' would silently stop sealing."""
    workflow = _workflow()
    assert "steps.guard.outputs.skip == 'false'" in workflow


# ---- Stepping aside, and who may record a miss --------------------------


def test_the_seal_step_respects_too_early():
    """A too-early run that sealed anyway would seal on the previous evening's
    weather run, hours before the window."""
    workflow = _workflow()
    assert "de_power_live.seal_wait" in workflow
    assert "steps.wait.outputs.too_early != 'true'" in workflow


def test_the_workflow_reads_the_verdict_the_wait_actually_emits(capsys, monkeypatch):
    """The same contract as the guard's, for the wait step.

    If the grep stopped matching what seal_wait prints, grep would exit
    non-zero and the run would fail before sealing - on every cron.
    """
    workflow = _workflow()
    pattern = re.search(r"grep -E '(\^too_early[^']+)'", workflow)
    assert pattern, "the wait step no longer greps a verdict out of seal_wait"
    verdict = re.compile(pattern.group(1))

    from de_power_live import seal_wait

    monkeypatch.setattr(seal_wait, "sleep_until", lambda target: None)
    for window in ("00:00", "23:59"):  # already past, and (almost always) too early
        monkeypatch.setattr(
            "sys.argv", ["seal_wait", "--window", window, "--max-wait-minutes", "1"]
        )
        assert seal_wait.main() == 0
        lines = capsys.readouterr().out.splitlines()
        assert sum(1 for line in lines if verdict.fullmatch(line)) == 1, lines


def test_early_attempts_are_identified_by_schedule():
    """An early run that fails must leave the day to the runs behind it."""
    workflow = _workflow()
    assert '"$EVENT_SCHEDULE" != "$LAST_SCHEDULED_CRON"' in workflow
    assert "steps.miss.outputs.recorded == 'true'" in workflow
    # Event values go through env, not into the script body.
    assert "${{ github.event.schedule }}\"" not in workflow


def test_the_gate_in_the_workflow_is_the_gate_in_the_code():
    match = GATE_RE.search(_workflow())
    assert match, "predict.yml no longer declares GATE_LOCAL"
    assert (int(match.group(1)), int(match.group(2))) == (AUCTION_CLOSE_LOCAL_HOUR, 0)


# ---- The outside trigger ----------------------------------------------------


def _miss_script() -> str:
    """The 'Record a miss' step as a shell script, inputs taken from env."""
    workflow = _workflow()
    block = workflow[workflow.index("      - name: Record a miss if sealing failed"):]
    body = block.split("run: |\n", 1)[1]
    lines = []
    for line in body.splitlines():
        if line and not line.startswith("          "):
            break
        lines.append(line[10:])
    script = "\n".join(lines) + "\n"
    # v1 interpolates the run id, a number GitHub controls; stand one in.
    return script.replace("${{ github.run_id }}", "1")


def _gnu_date() -> bool:
    import subprocess

    probe = subprocess.run(["date", "-d", "today 12:00", "+%s"], capture_output=True, text=True)
    return probe.returncode == 0


def _run_miss(tmp_path, *, event: str, schedule: str = "", final: str = "", gate_open: bool):
    """Run the step with a stand-in `python` that only reports being called."""
    import os
    import stat
    import subprocess

    if PREDICT_WORKFLOW.name == "predict.yml" and not _gnu_date():
        pytest.skip("v1 miss step uses GNU date")
    fake = tmp_path / "bin"
    fake.mkdir(exist_ok=True)
    stub = fake / "python"
    stub.write_text("#!/bin/sh\necho RECORDED \"$@\"\n")
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    last = LAST_CRON_RE.search(_workflow())
    env = {
        **os.environ,
        "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}",
        "EVENT_NAME": event,
        "EVENT_SCHEDULE": schedule,
        "FINAL_ATTEMPT": final,
        "RUN_ID": "1",
        "TARGET": "2026-12-25",
        "GATE": "4102444800" if gate_open else "1",
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_OUTPUT": str(tmp_path / "out"),
        "LAST_SCHEDULED_CRON": f"{last.group(1)} {last.group(2)} * * *",
        # Today's gate at 23:59 local is still open; at 00:00 it has closed.
        "GATE_LOCAL": "23:59" if gate_open else "00:00",
    }
    result = subprocess.run(["bash", "-e", "-c", _miss_script()], capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stdout + result.stderr
    return "RECORDED" in result.stdout


def test_the_workflow_reads_final_attempt_through_env():
    workflow = _workflow()
    assert "FINAL_ATTEMPT: ${{ github.event.inputs.final_attempt }}" in workflow
    assert '[ "$FINAL_ATTEMPT" = "false" ]' in workflow
    assert "inputs.final_attempt }}\"" not in workflow


@pytest.mark.parametrize(
    "event,schedule,final,gate_open,recorded",
    [
        # The outside trigger's first dispatch leaves the day to its second.
        ("workflow_dispatch", "", "false", True, False),
        # Only v1 can finalise a miss on dispatch before the gate.
        ("workflow_dispatch", "", "true", True, True),
        ("workflow_dispatch", "", "", True, True),
        # After the gate, every run records the miss.
        ("workflow_dispatch", "", "false", False, True),
        # Scheduled runs are unchanged.
        ("schedule", "0 0 * * *", "", True, False),
        ("schedule", "0 0 * * *", "", False, True),
    ],
)
def test_who_records_a_miss(tmp_path, event, schedule, final, gate_open, recorded):
    if gate_open and PREDICT_WORKFLOW.name == "predict-v2.yml":
        recorded = False
    assert _run_miss(tmp_path, event=event, schedule=schedule, final=final, gate_open=gate_open) is recorded


def test_only_v1_last_cron_records_a_miss_before_the_gate(tmp_path):
    last = LAST_CRON_RE.search(_workflow())
    recorded = _run_miss(
        tmp_path, event="schedule", schedule=f"{last.group(1)} {last.group(2)} * * *", gate_open=True
    )
    assert recorded is (PREDICT_WORKFLOW.name == "predict.yml")


# ---- A run queued behind another seal ---------------------------------------


def _step(name: str) -> str:
    workflow = _workflow()
    block = workflow[workflow.index(f"      - name: {name}\n"):]
    return re.split(r"\n      - |\n      # ", block, maxsplit=1)[0]


def _step_script(name: str) -> str:
    body = _step(name).split("run: |\n", 1)[1]
    script = "\n".join(line[10:] for line in body.splitlines()) + "\n"
    assert "${{" not in script
    return script


def _git(cwd: Path, *args: str) -> str:
    import subprocess

    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _queued_run(tmp_path: Path, sealed_meanwhile: str | None) -> tuple[int, str]:
    """Replay a run that checked out main before another run pushed.

    ``sealed_meanwhile`` is the content the other run pushed as the target
    day's forecast, or None if it pushed nothing. Runs the workflow's own
    refresh and recheck steps, and returns the recheck's exit code and output.
    """
    import os
    import shutil
    import subprocess

    target = "2026-12-22"
    predictions = "predictions/v2" if PREDICT_WORKFLOW.name == "predict-v2.yml" else "predictions"
    remote, first, queued = (tmp_path / name for name in ("remote.git", "first", "queued"))
    _git(tmp_path, "init", "-q", "--bare", str(remote))
    _git(tmp_path, "clone", "-q", str(remote), str(first))
    _git(first, "config", "user.name", "t")
    _git(first, "config", "user.email", "t@example.invalid")
    # The guard finds predictions/ relative to its own file, so the package
    # has to live inside the checkout, as it does on the runner.
    package = first / "src" / "de_power_live"
    package.mkdir(parents=True)
    for name in ("__init__.py", "seal_guard.py"):
        shutil.copy(REPO_ROOT / "src" / "de_power_live" / name, package / name)
    _git(first, "add", "-A")
    _git(first, "commit", "-q", "-m", "init")
    _git(first, "push", "-q", "origin", "HEAD")
    _git(tmp_path, "clone", "-q", str(remote), str(queued))

    if sealed_meanwhile is not None:
        path = first / predictions / f"{target}.json"
        path.parent.mkdir(parents=True)
        path.write_text(sealed_meanwhile, encoding="utf-8")
        _git(first, "add", "-A")
        _git(first, "commit", "-q", "-m", "seal")
        _git(first, "push", "-q", "origin", "HEAD")

    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "python").symlink_to(sys.executable)
    output = tmp_path / "out"
    output.touch()
    env = {
        **os.environ,
        "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}",
        "PYTHONPATH": str(queued / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_OUTPUT": str(output),
        "TARGET": target,
    }
    code = 0
    for name in ("Refresh the checkout after the wait", "Check again on the refreshed checkout"):
        result = subprocess.run(
            ["bash", "-e", "-c", _step_script(name)], cwd=queued, capture_output=True, text=True, env=env
        )
        code = result.returncode
        if name.startswith("Refresh"):
            assert code == 0 and "::warning::" not in result.stdout, result.stdout + result.stderr
    return code, output.read_text(encoding="utf-8")


def _valid_seal() -> str:
    import json

    return json.dumps(
        {
            "delivery_date_local": "2026-12-22",
            "sealed_at_utc": "2026-12-21T06:40:00+00:00",
            "auction_closes_utc": "2026-12-21T11:00:00+00:00",
            "minutes_before_close": 260.0,
            "model_version": "v",
            "model_source_sha256": "0" * 64,
            "n_hours": 1,
            "predictions": [
                {
                    "hour_utc": "2026-12-21T23:00:00+00:00",
                    "call_a_price_eur_mwh": 1.0,
                    "call_b_prob_negative": 0.0,
                }
            ],
        }
    )


def test_a_queued_run_steps_aside_once_the_day_is_sealed(tmp_path):
    """From 2026-12-17 a run held behind the sealing run started from the older
    commit, tried to seal the sealed day, and failed: two alarms a day."""
    assert _queued_run(tmp_path, _valid_seal()) == (0, "skip=true\n")


def test_a_queued_run_still_seals_an_unsealed_day(tmp_path):
    """If the run ahead of it failed, the queued run is the retry."""
    assert _queued_run(tmp_path, None) == (0, "skip=false\n")


def test_a_queued_run_fails_on_an_unusable_seal(tmp_path):
    code, output = _queued_run(tmp_path, '{"delivery_date_local": "2026-12-22"')
    assert code != 0
    assert output == ""


def test_the_seal_step_obeys_the_second_check():
    workflow = _workflow()
    order = [
        workflow.index(f"- name: {name}")
        for name in (
            "Refresh the checkout after the wait",
            "Check again on the refreshed checkout",
            "Seal tomorrow's forecast",
        )
    ]
    assert order == sorted(order)
    assert "id: recheck" in _step("Check again on the refreshed checkout")
    assert "steps.recheck.outputs.skip == 'false'" in _step("Seal tomorrow's forecast").split("run:", 1)[0]
    # The two checks must run under the same conditions as each other, or the
    # seal step could wait on an answer that is never given.
    condition = re.compile(r"^        if: (.+)$", re.MULTILINE)
    refresh = condition.search(_step("Refresh the checkout after the wait")).group(1)
    assert condition.search(_step("Check again on the refreshed checkout")).group(1) == refresh
