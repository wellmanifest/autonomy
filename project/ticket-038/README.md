# Ticket 038: Specify autonomous coding ticket admission contract for issue 47

- **ID**: ticket-038
- **Owner**: gemini-antigravity (owner-authorized reconciliation of ticket-029 and ticket-032)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Issue**: `wellmanifest/autonomy#47`

## Authorization

`SESSION_EXECUTION_AUTHORIZATION`: Explicitly authorized by the repository owner on 2026-12-29 after reviewing `.subactor/recovery/reconcile-ticket-029/report.json` (local branch `ticket/029-coding-agent-plf-30296` deleted with verified bundle preserved; untracked `project/ticket-032/` preserved under `.subactor/recovery/preserved-ticket-032/`).

## Goal and scope

Add normative Section 8.1 to `spec/AUTONOMY_STANDARD.md` defining the portable autonomous coding ticket admission contract as the single public interface change prerequisite for `wellmanifest/autonomy#45`.

Out of scope: JSON schema, checker implementation, CLI exposure, and conformance fixtures (`#45`), runtime integration (`wellmanifest/wellman#123`, `semcod/planfile#477`), and existing manifest validation behavior.

## Acceptance criteria

- [x] AC-01: Require identifiable repository, trusted executor/operation binding, goal, bounded repository scope, observable success criteria, and stable ticket identity, naming existing field owners.
- [x] AC-02: Specify rejection of unsupported operations (including unknown operation with known executor via `UNSUPPORTED_OPERATION`), unbounded scopes (`UNBOUNDED_SCOPE`), and escaping scopes (`ESCAPING_SCOPE`); state validation never executes operations or grants authority.
- [x] AC-03: Define deterministic decisions (`admitted`, `needs_input`, `rejected`), stable reason codes, `missingFields`, idempotent replay, and identity-preserving correction.
- [x] AC-04: Preserve existing manifest behavior and pass `self-test`, unit tests, and repository governance on actual base/head (`PASS autonomy self-test`, `52 tests OK`, `GOV-PASS 0 errors 0 warnings`, `wellman check valid=True`).

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
