# Branch ruleset template

`baseline.json` is an importable GitHub branch ruleset for repositories
created from this template. GitHub does **not** read files under
`.github/rulesets/` automatically; the file is a versioned import template.

## Import

1. Repository → **Settings → Rules → Rulesets → New ruleset → Import a
   ruleset**
2. Select `baseline.json`, review the rules, **Create**.

Or via CLI:

```powershell
gh api --method POST repos/<owner>/<repo>/rulesets --input .github/rulesets/baseline.json
```

## Required checks

The required contexts are the stable job names of this template's workflows:
`tests`, `actionlint`, `hook-regeln`, `zizmor`, and `dependency-review`.
These five match the live `baseline` ruleset of this repository. Add further
contexts only after the matching workflow exists in the repository - a
required check that never reports blocks merging permanently. The
`permission-guard` workflow ships with this template and reports a check of
the same name, but it is deliberately **not** a required context here.

The ruleset also requires a pull request (0 approvals) and forbids deletion
and force-pushes of the default branch. Note that
`strict_required_status_checks_policy` is enabled: a branch must be up to
date with its base before merging.
