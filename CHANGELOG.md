# Changelog

## Unreleased

- Initial template: ruff, pyright, pytest, pip-audit, GitHub Actions, local Git
  hooks and the reusable permission-guard workflow.
- Ruff security rules (flake8-bandit, `S`) enabled; `S101` (assert) is
  ignored in `tests/` only.
- CI hardening: every action pinned to a full commit SHA,
  `persist-credentials: false`, fail-closed collector jobs (`tests`,
  `permission-guard`); guard caller moved to
  `pskraemer11/OpenCode-permission-guard` at a pinned SHA.
- Ruleset template (`.github/rulesets/baseline.json`) aligned to the five
  live required checks: `tests`, `actionlint`, `hook-regeln`, `zizmor`,
  `dependency-review`. `permission-guard` runs but is not required.
- Tool pins updated (ruff 0.17.5, pytest 9.2.0, pyright 1.1.414,
  pip-audit 2.10.1); `tmp_path`-free test convention via `tests/conftest.py`.
- `scripts/ship.ps1` added: branches, opens the PR with an explicit
  number, waits for checks and for `mergeStateStatus` CLEAN before
  merging, then pulls the default branch.
- Optional template-sync check in `.githooks/pre-push`: compares this repo
  with `~/.agents` via the manifest there; warn-only by default,
  `TEMPLATE_SYNC_STRICT=1` blocks, `TEMPLATE_SYNC_SKIP=1` disables.
