# Python project template

Reproducible Python 3.12 baseline for new repositories: ruff, pyright, pytest,
pip-audit, GitHub Actions, local Git hooks and the shared permission-guard
workflow.

## Quick start

1. Create a repository from this template (GitHub **Use this template**).
2. Rename `src/starter_app` (see [What `starter_app` is](#what-starter_app-is))
   and adjust `pyproject.toml`, `README.md` and `AGENTS.md` for the new project.
3. Install the pinned tools and run the checks:

   ```powershell
   python -m pip install -r requirements-ci.txt
   python -m ruff check .
   python -m ruff format --check .
   python -m pyright
   python -m pytest -q
   ```

4. Activate the local hooks once per clone:

   ```powershell
   pwsh -File .\scripts\enable-hooks.ps1
   ```

5. Push and confirm the five required checks: `tests`, `actionlint`,
   `hook-regeln`, `zizmor` and `dependency-review`. The `permission-guard`
   workflow also runs, but it is not a required check.

## What is included

| Path                                     | Purpose                                                        |
| ---------------------------------------- | -------------------------------------------------------------- |
| `pyproject.toml`                         | Ruff, pytest and pyright configuration                         |
| `requirements-ci.txt`                    | Pinned check tools (ruff, pytest, pyright, pip-audit)          |
| `src/starter_app/`                       | Placeholder package; rename it, see below                      |
| `tests/test_smoke.py`                    | Smoke test; replace it with real tests                         |
| `.github/workflows/tests.yml`            | Lint, formatting, types, audit and tests on Ubuntu and Windows |
| `.github/workflows/actionlint.yml`       | Static check of the workflow files                             |
| `.github/workflows/hook-regeln.yml`      | Secret and privacy scan for the push/PR range                  |
| `.github/workflows/permission-guard.yml` | Reusable permission-guard test suite                           |
| `.github/dependabot.yml`                 | Weekly pip and GitHub Actions updates                          |
| `.githooks/`                             | commit-msg, pre-commit, pre-push and the test gate             |
| `scripts/enable-hooks.ps1`               | Sets `core.hooksPath` for the current clone                    |
| `scripts/ship.ps1`                       | Maintainer ship flow via branch and PR (waits, merges, pulls)  |
| `tools/githooks-test/testrun.sh`         | Five behaviour probes for the pre-push hook                    |

## What `starter_app` is

`starter_app` is a placeholder name, not a library and not example code. It is
the Python package that every new repository needs so the check tools have
something to read:

```text
src/starter_app/__init__.py   a docstring and __version__ = "0.1.0"
tests/test_smoke.py           imports __version__ and asserts that it is set
```

**Why it exists.** On a repository without any Python file, ruff and pyright
find nothing to check, and pytest exits with code 5 ("no tests collected").
Exit code 5 is not a success. A CI run that checks nothing still looks green,
which is worse than a visible failure. The placeholder package and its smoke
test make the baseline verifiable from the first commit.

**What "rename `starter_app`" means.** Replace the name everywhere it appears,
then replace the content. Four steps:

1. Rename the directory: `src/starter_app` becomes `src/<your_package>`.
2. Rename the import in `tests/test_smoke.py`:
   `from starter_app import __version__` becomes
   `from <your_package> import __version__`.
3. Update the path in this README and in `AGENTS.md`.
4. Put real code into the package and real tests into `tests/`; the smoke test
   is a placeholder too and can be deleted once real tests exist.

Example for a project called `mytool`:

```text
before                                after
src/starter_app/__init__.py           src/mytool/__init__.py
tests/test_smoke.py                   tests/test_mytool.py
from starter_app import __version__   from mytool import __version__
```

The package name must be a valid Python identifier: lowercase letters, digits
and underscores, not starting with a digit. Common choices are the project name
with hyphens replaced by underscores (`my-tool` becomes `my_tool`).

The offline starter that ships with the `python-project-init` skill does not
rename anything; the skill document describes the manual steps and the
`New-PythonProject.ps1` script in the same skill performs this rename
automatically.

## Local hooks

The hooks are not active by default; `core.hooksPath` is local Git
configuration. Run `scripts/enable-hooks.ps1` once per clone. `pre-commit`
checks staged changes (gitleaks, privacy guard) and runs the test gate when a
path matches `.githooks/test-gate.conf`; `pre-push` always runs the full gate.
It also runs the optional template-sync check against `~/.agents` when the
checker is present (warn-only unless `TEMPLATE_SYNC_STRICT=1`;
`TEMPLATE_SYNC_SKIP=1` disables it).

The hook files are pinned to LF in `.gitattributes`; a CRLF shebang makes them
unusable.

## CI

The workflow set is the same baseline used in the other repositories:

- `tests`: ruff check, ruff format check, pyright, pip-audit, pytest.
- `actionlint`: checks `.github/workflows` for expression and context errors.
- `hook-regeln`: runs the same `.githooks/pre-push` used locally.
- `permission-guard`: calls the public reusable workflow
  `pskraemer11/OpenCode-permission-guard/.github/workflows/guard.yml@b5e5b94d7641ca6c0d50eff1685623d3d249f216`.
  The workflow exists, but `permission-guard` is not a required check.
- `dependency-review`: blocks pull requests that add vulnerable or disallowed
  dependencies (free for public repositories).
- `zizmor`: static analysis of the workflows; every action is pinned to a full
  commit SHA, so `zizmor` is a required check.

CodeQL is enabled through GitHub's default setup (Settings → Code security), not
through a workflow file; it is free for public repositories. `zizmor` runs with
`advanced-security: false`, so it also works on private repositories without a
Code Security license. CodeQL and dependency review on private repositories
require GitHub Code Security.

GitHub rulesets should require the existing checks before merging, require a pull
request, and enable secret scanning with push protection. For a solo maintainer
the `pull_request` rule needs 0 required approvals: GitHub cannot approve your
own PR, so a classic 1-approval rule is unfulfillable. Add a second maintainer
before raising the count to 1 and enabling code-owner review. On GitHub Free
these controls require a public repository. Automatic Copilot review is
intentionally not configured; review runs locally via `/review` to keep AI
credit usage under control.

## License

MIT; see [LICENSE](LICENSE).
