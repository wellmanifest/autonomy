# Ticket 046: standardize cotutorial operational and decision procedures as default

- **ID**: ticket-046
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2027-01-02

## Goal and scope

Add normative Section 6.3 ("Operational and decision procedure reuse (CoTutorial
default)") to `spec/AUTONOMY_STANDARD.md`, establishing CoTutorial built-in
templates and parameterized registry `ops-*` procedures as the default surface
for operational and decision tasks before authoring ad-hoc shell wrappers, while
preserving `grantAuthorityFromReceipt=false` and strict authority separation
aligned with `wellmanifest/loop` (`LOOP-INV-008`), `wellmanifest/deployment`
(`deploy-cotutorial-operations-default`), and `wellmanifest/plesk`
(`PLS-OPS-001`).

## Acceptance criteria

- [x] AC-01: Scoped strictly to `spec/AUTONOMY_STANDARD.md`, `project/ticket-046/**`, and `project/TICKETS.md`.
- [x] AC-02: `spec/AUTONOMY_STANDARD.md` documents discovery (`templates`, `registry list`, `decide`/`ask`, `plan`, `verify --allow-shell-probes`, `receipt verify`), `NEEDS_SCENARIO` promotion, and `grantAuthorityFromReceipt=false`.
- [x] AC-03: Unit tests, `autonomy_check.py self-test`, `compileall`, governance check, and `wellman check` run cleanly.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
