# Ticket 045: Hold standalone owner input placeholder success criteria

- **ID**: ticket-045
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Fix `P0-B` from Atlas `r6.82`: a ticket with
`successCriteria: ["owner input is required"]` previously passed admission with
`admitted=true` and `draftPlanAllowed=true`. Add standalone
`"owner input is required"` and `"owner decision is required"` (with optional
trailing period and `"before this envelope becomes plannable work."` suffix)
to the whole-value placeholder check in `src/autonomous_ticket_intake_rules.py`,
document them in `spec/AUTONOMY_STANDARD.md` §8.1, and add regression and
schema-vs-semantic parity tests in `tests/test_autonomous_ticket_intake.py`.

`SESSION_EXECUTION_AUTHORIZATION`: authorized by the user's explicit
continuation request (`kontynuuj`). Publication proceeds only through the
declared promoted Local Validator (`autonomous-validator-proof`).

## Acceptance criteria

- [x] AC-01: Standalone `"owner input is required"`, `"Owner input is required."`, `"owner input is required before this envelope becomes plannable work."`, `"owner decision is required"`, `"Owner decision is required."` (string and object forms) and mixed lists containing them yield `admitted=False`, `decision="needs_input"`, `MISSING_SUCCESS_CRITERIA`, and `draft_plan_allowed=False`.
- [x] AC-02: Measurable criteria mentioning `"owner input is required"` or `"owner decision"` remain `admitted=True` and `draft_plan_allowed=True`.
- [x] AC-03: JSON Schema stays unchanged (`Draft202012Validator.check_schema` passes) while `admit_ticket` and `autonomy_check.py intake` both hold the standalone placeholder envelope.
- [x] AC-04: Unit tests, `autonomy_check.py self-test`, `./project/governance-check.sh`, `wellman check`, GitHub Actions, and `onedev/local-verify` pass on the PR head.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
