# Changelog

## Unreleased

- Initial template: ruff, pyright, pytest, pip-audit, GitHub Actions, local Git
  hooks and the reusable permission-guard workflow.
- Ruff security rules (flake8-bandit, `S`) enabled; `S101` (assert) is
  ignored in `tests/` only.
