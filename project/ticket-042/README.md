# Ticket 042: Align autonomous ticket intake schema, checker, and owner #56 rules

- **ID**: ticket-042
- **Owner**: agent:antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: VALIDATION
- **Created**: 2026-12-30

## Goal and scope

Align `schemas/autonomous-ticket-intake.schema.json`, `src/autonomous_ticket_intake.py`,
`src/autonomous_ticket_intake_rules.py`, `spec/AUTONOMY_STANDARD.md` (§8.1), and
`tests/test_autonomous_ticket_intake.py` to close F4 schema↔checker divergences and
implement the owner design decisions recorded on `wellmanifest/autonomy#56` (comments #3–#5):

- Strict schema↔checker structural parity: require `schema`, reject unknown fields at
  every closed object level, remove silent aliases (`ticket_id`, `ticket`, root
  `allowedPaths`, `scope.paths`, `acceptanceCriteria`, `goal` dict without `title`),
  and validate `ticketId`/`repository` without silently stripping whitespace.
- Separate producer-declared missing inputs (`missingInputs`) reusing existing `MISSING_*`
  reason codes; a field listed in `missingInputs` yields `needs_input` even if populated,
  and unknown/mismatched entries are `rejected`.
- Reject whole-value trimmed case-insensitive placeholder success criteria (including
  `TBD`, `do ustalenia`, and the generated waiting notice) as `MISSING_SUCCESS_CRITERIA`,
  without rejecting real criteria that merely mention `"TBD"`.
- Optional closed `consent` object (`valid`/`missing`/`expired`/`revoked` plus optional
  `grantId`/`expiresAt` evaluated against optional `at`).
- Emit `draftPlanAllowed: true` when `admitted` OR when `MISSING_SCOPE` is the sole gap
  (`needs_input`), while keeping execution/claim/start blocked (`admitted: false`).
- Document every normative reason code in `spec/AUTONOMY_STANDARD.md` §8.1.

## Authority

`SESSION_EXECUTION_AUTHORIZATION`: user instructed continuation of Atlas r6.72 P0-2
(`wellmanifest/autonomy#56`) using `cotutorial` for decisions and operations.

## Acceptance criteria

- [x] AC-01: Schema validates as Draft 2020-12 and every admitted document validates against it.
- [x] AC-02: All F4 divergence cases and all 9 `#56` comment #5 qualification cases pass.
- [x] AC-03: Every reason code constant in `autonomous_ticket_intake.py` is documented in `spec/AUTONOMY_STANDARD.md` §8.1.
- [x] AC-04: Existing manifest tests, `self-test`, `compileall`, `ruff` (if installed), `wellman check`, and `./project/governance-check.sh --actor agent` report 0 errors.

## Non-goals

- Do not roll out rules to the central Planfile queue or mutate deployed runtimes.
- Do not modify existing autonomy manifest/profile validation or foreign worktree `ticket-026`.
- Do not close `wellmanifest/autonomy#56` (downstream transition tracking remains open).
