# Ticket 039: implement-autonomous-coding-ticket-admission-checker

- **ID**: ticket-039
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-29

## Goal and scope

Implement the portable autonomous coding ticket admission contract published in `spec/AUTONOMY_STANDARD.md` Section 8.1 (`#47`, `ticket-038`), closing `wellmanifest/autonomy#45` (recovering from `PLF-30296` / `29ff3073` with hardened operation-binding and scope-path checks):

- `schemas/autonomous-ticket-intake.schema.json`: closed Draft 2020-12 schema with explicit field owners.
- `src/autonomous_ticket_intake.py`: dependency-free admission checker enforcing trusted executor-to-operation capability binding (`UNSUPPORTED_OPERATION`), validating every supplied scope path (`UNBOUNDED_SCOPE`, `ESCAPING_SCOPE`), rejecting synthetic/unbound routes, and guaranteeing idempotent replay and identity-preserving correction with zero side effects.
- `src/autonomy_check.py`: wire `INTAKE_SCHEMAS` into `validate_document()` and expose `intake` CLI subcommand via `run_intake_cli()` (kept under 500 lines).
- `tests/test_autonomous_ticket_intake.py`: positive, missing-input, negative, idempotence, same-ID correction, schema, and CLI regression coverage.

## Acceptance criteria

- [x] AC-01: Schema validates as Draft 2020-12 JSON and all unit tests pass.
- [x] AC-02: Existing manifest checks, `self-test`, and `compileall` pass unchanged.
- [x] AC-03: `ruff`, `wellman check`, and `./project/governance-check.sh --actor agent` report 0 errors.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose and raw command logs are not required delivery output.
