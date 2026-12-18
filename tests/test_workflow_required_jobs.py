"""Regression tests for the stable collector jobs in the CI workflows.

The ``tests`` collector is the stable required check name used by the
repository ruleset; the ``permission-guard`` collector uses the same
stable-name pattern but is not a required check in the live ruleset. Both
must run after every predecessor outcome and must only report success when
the predecessor succeeded; otherwise GitHub marks them ``skipped`` and a
required check can pass without the real work having succeeded.

The tests parse the stored ``if:``/``run:``/``continue-on-error:`` lines of
the workflows with the standard library only and simulate GitHub's
job/step conditions for each predecessor result. A step only counts as
failing when a line consists solely of an executable ``exit 1`` command;
text merely mentioned by another command does not fail it. PyYAML is
deliberately not used: it is not pinned in
``requirements-ci.txt``, so importing it would make the suite depend on an
unpinned, environment-specific package. The simulation covers success,
failure, skipped and cancelled predecessor results.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TESTS_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "tests.yml"
GUARD_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "permission-guard.yml"

ALL_RESULTS = ("success", "failure", "skipped", "cancelled")

# (workflow, collector job, job it needs)
COLLECTOR_JOBS = (
    (TESTS_WORKFLOW, "tests", "python"),
    (GUARD_WORKFLOW, "permission-guard", "guard"),
)


@dataclass(frozen=True)
class Step:
    """One step of a collector job, as stored in the workflow file."""

    condition: str | None
    run: str
    continue_on_error: bool = False


@dataclass(frozen=True)
class Job:
    """The parts of a collector job that decide its result."""

    condition: str | None
    needs: str | None
    steps: tuple[Step, ...]


def _job_block(lines: list[str], job: str) -> list[str]:
    """Return the lines belonging to ``job`` (indent level 2) in a workflow."""
    start = next(index for index, line in enumerate(lines) if re.match(rf"^  {re.escape(job)}:\s*$", line))
    block: list[str] = []
    for line in lines[start + 1 :]:
        if line.strip() and len(line) - len(line.lstrip(" ")) <= 2:
            break
        block.append(line)
    return block


def _parse_job(path: Path, job: str) -> Job:
    """Extract the stored condition, ``needs`` and steps of one job."""
    lines = path.read_text(encoding="utf-8").splitlines()
    block = _job_block(lines, job)

    condition: str | None = None
    needs: str | None = None
    steps: list[Step] = []
    current: dict[str, str] | None = None
    run_indent: int | None = None

    def finish_step() -> None:
        if current is not None:
            steps.append(
                Step(
                    condition=current.get("if"),
                    run=current.get("run", ""),
                    continue_on_error=current.get("continue-on-error", "").strip().lower() == "true",
                )
            )

    for line in block:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        if run_indent is not None:
            if not stripped or indent > run_indent:
                if current is not None and stripped:
                    existing = current.get("run", "")
                    current["run"] = f"{existing}\n{stripped}" if existing else stripped
                continue
            run_indent = None
        if stripped.startswith("- name:"):
            finish_step()
            current = {}
            continue
        if current is None:
            # Job-level keys appear before the first step.
            if indent == 4 and stripped.startswith("if:"):
                condition = stripped[3:].strip()
            elif indent == 4 and stripped.startswith("needs:"):
                needs = stripped[6:].strip()
            continue
        if indent == 8 and stripped.startswith("if:"):
            current["if"] = stripped[3:].strip()
        elif indent == 8 and stripped.startswith("continue-on-error:"):
            current["continue-on-error"] = stripped[len("continue-on-error:") :].strip()
        elif indent == 8 and stripped.startswith("run:"):
            value = stripped[4:].strip()
            if value.startswith("|"):
                run_indent = indent
            else:
                current["run"] = value
    finish_step()
    return Job(condition=condition, needs=needs, steps=tuple(steps))


def _normalize(condition: str) -> str:
    """Strip the optional ``${{ ... }}`` wrapper from a condition."""
    text = condition.strip()
    if text.startswith("${{") and text.endswith("}}"):
        text = text[3:-2].strip()
    return text


def _evaluate(condition: str, needed_job: str, result: str) -> bool:
    """Evaluate a stored condition for one predecessor result.

    Only the condition shapes used by the collector jobs are supported;
    anything else fails the test instead of being silently treated as true.
    """
    text = _normalize(condition)
    if text == "always()":
        return True
    match = re.match(r"^needs\.([\w-]+)\.result\s*(==|!=)\s*'([^']+)'$", text)
    assert match is not None, f"unsupported stored condition: {condition!r}"
    assert match.group(1) == needed_job, "condition references the wrong job"
    assert match.group(3) == "success", "condition must compare against success"
    outcome = result == "success"
    return outcome if match.group(2) == "==" else not outcome


def _is_executable_exit_one(run: str) -> bool:
    """Return True only for a line consisting solely of an ``exit 1`` command.

    A line that merely mentions the text, such as an ``echo`` of it, does not
    fail a step. An optional trailing ``;`` and shell comment are allowed;
    composite commands after ``exit 1`` are deliberately not recognised.
    """
    return any(re.fullmatch(r"exit\s+1\s*;?(?:\s+#.*)?", line.strip()) for line in run.splitlines())


def _simulated_outcome(job: Job, needed_job: str, result: str) -> str:
    """Simulate the collector job outcome for one predecessor result."""
    if job.condition is None:
        # GitHub's implicit success() condition for a job with needs.
        runs = result == "success"
    else:
        runs = _evaluate(job.condition, needed_job, result)
    if not runs:
        return "skipped"
    for step in job.steps:
        step_runs = step.condition is None or _evaluate(step.condition, needed_job, result)
        if step_runs and not step.continue_on_error and _is_executable_exit_one(step.run):
            return "failure"
    return "success"


@pytest.mark.parametrize(("workflow", "job_name", "needed_job"), COLLECTOR_JOBS)
@pytest.mark.parametrize("result", ALL_RESULTS)
def test_collector_job_evaluates_every_predecessor_result(
    workflow: Path, job_name: str, needed_job: str, result: str
) -> None:
    """The collector runs always() and only succeeds on predecessor success."""
    job = _parse_job(workflow, job_name)
    assert job.needs == needed_job
    assert job.condition is not None and _normalize(job.condition) == "always()"

    expected = "success" if result == "success" else "failure"
    assert _simulated_outcome(job, needed_job, result) == expected


@pytest.mark.parametrize(("workflow", "job_name", "needed_job"), COLLECTOR_JOBS)
def test_simulated_failure_ignores_echoed_exit_1_text(
    workflow: Path, job_name: str, needed_job: str, tmp_path: Path
) -> None:
    """An echo mentioning exit 1 is not an executable failure command."""
    text = workflow.read_text(encoding="utf-8")
    mutated = text.replace("run: exit 1", 'run: echo "exit 1"', 1)
    assert mutated != text
    path = tmp_path / workflow.name
    path.write_text(mutated, encoding="utf-8")
    job = _parse_job(path, job_name)
    assert _simulated_outcome(job, needed_job, "failure") == "success"
    assert _simulated_outcome(job, needed_job, "success") == "success"


@pytest.mark.parametrize(("workflow", "job_name", "needed_job"), COLLECTOR_JOBS)
def test_simulated_failure_ignores_continue_on_error_exit_1(
    workflow: Path, job_name: str, needed_job: str, tmp_path: Path
) -> None:
    """A tolerated exit 1 step must not fail the simulated collector job."""
    text = workflow.read_text(encoding="utf-8")
    mutated = text.replace("run: exit 1", "run: exit 1\n        continue-on-error: true", 1)
    assert mutated != text
    path = tmp_path / workflow.name
    path.write_text(mutated, encoding="utf-8")
    job = _parse_job(path, job_name)
    assert _simulated_outcome(job, needed_job, "failure") == "success"
    assert _simulated_outcome(job, needed_job, "success") == "success"


def test_block_run_preserves_lines_for_executable_exit_one(tmp_path: Path) -> None:
    """A block ``run: |`` keeps its line boundaries for the simulation.

    Only a line consisting solely of ``exit 1`` fails the step; the same
    text as part of an ``echo`` line does not. If block lines were joined
    with a space instead of a newline, the executable ``exit 1`` line would
    merge into the preceding line and be missed.
    """

    def synthetic_workflow(name: str, fail_step_run: str) -> Path:
        text = (
            "jobs:\n"
            "  collector:\n"
            "    if: always()\n"
            "    needs: python\n"
            "    steps:\n"
            "      - name: Predecessor result\n"
            "        if: needs.python.result == 'success'\n"
            '        run: echo "passed."\n'
            "      - name: Fail when predecessor did not succeed\n"
            "        if: needs.python.result != 'success'\n"
            "        run: |\n"
            f"{fail_step_run}"
        )
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    executable = _parse_job(
        synthetic_workflow("executable.yml", '          echo "predecessor failed"\n          exit 1\n'),
        "collector",
    )
    assert executable.steps[-1].run == 'echo "predecessor failed"\nexit 1'
    assert _simulated_outcome(executable, "python", "failure") == "failure"
    assert _simulated_outcome(executable, "python", "success") == "success"

    echoed = _parse_job(
        synthetic_workflow("echoed.yml", '          echo "predecessor failed"\n          echo "exit 1"\n'),
        "collector",
    )
    assert echoed.steps[-1].run == 'echo "predecessor failed"\necho "exit 1"'
    assert _simulated_outcome(echoed, "python", "failure") == "success"
    assert _simulated_outcome(echoed, "python", "success") == "success"


@pytest.mark.parametrize(("workflow", "job_name", "_needed_job"), COLLECTOR_JOBS)
def test_collector_keeps_required_check_name(workflow: Path, job_name: str, _needed_job: str) -> None:
    """The displayed check name must stay stable and equal to the job ID."""
    block = _job_block(workflow.read_text(encoding="utf-8").splitlines(), job_name)
    names = [line.strip()[len("name:") :].strip() for line in block if line.startswith("    name:")]
    assert names == [job_name]


def test_guard_caller_uses_pinned_reusable_workflow() -> None:
    """The reusable guard workflow is called with a full commit pin.

    Owner, repository name and the concrete pin are deliberately not fixed:
    only the shape is checked here (full commit SHA instead of a branch
    name), so a later pin refresh does not rewrite this test. The rename to
    OpenCode-permission-guard and the full-SHA pin are already in place in
    the workflow; this test only guards the shape.
    """
    text = GUARD_WORKFLOW.read_text(encoding="utf-8")
    uses = re.search(r"^\s+uses:\s*(\S+)", text, flags=re.MULTILINE)
    assert uses is not None
    assert re.fullmatch(r"[^/\s]+/[^/\s]+/\.github/workflows/guard\.yml@[0-9a-f]{40}", uses.group(1))
    assert "@main" not in uses.group(1)


def test_tests_workflow_keeps_pinned_actions() -> None:
    """The pre-existing full-commit pins and credential setting stay untouched.

    The concrete pins are matched by shape only, so a later pin refresh does
    not rewrite this test; what must hold is that both actions stay pinned to
    a full commit SHA with a version comment.
    """
    text = TESTS_WORKFLOW.read_text(encoding="utf-8")
    assert re.search(r"actions/checkout@[0-9a-f]{40}\s+#\s+v\S+", text)
    assert re.search(r"actions/setup-python@[0-9a-f]{40}\s+#\s+v\S+", text)
    assert "persist-credentials: false" in text
