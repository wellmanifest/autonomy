# Ticket 035: Sync pyproject.toml version to 0.8.1

- **ID**: ticket-035
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-28
- **Related**: `PLF-001` (`DIAGIT-REL-010`, `PYTHON_VERSION_FILES_DESYNC`)

## Goal and scope

Synchronize `pyproject.toml` `project.version` (`0.1.0.dev0` -> `0.8.1`) with
`VERSION`, `profiles/subactor-semcod.profile.json`, `examples/dsl-manifest.json`,
and `examples/valid/project.autonomy.json` to clear `wellman check`
`PYTHON-DIST-001`.

## Acceptance criteria

- [x] AC-01: `pyproject.toml` declares `version = "0.8.1"`, matching `VERSION`.
- [x] AC-02: `python3 src/autonomy_check.py self-test`, unit tests, and `./project/governance-check.sh --actor agent` pass.
- [x] AC-03: `wellman check` no longer reports `PYTHON-DIST-001`.
