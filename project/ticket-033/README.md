# Ticket 033: Autonomy section 10.5 registry DSL and dual-source wakeup

- **ID**: ticket-033
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-13

## Goal and scope

Publish section 10.5 of the autonomy standard and bind the corresponding
declarative registry DSL, dual-source wakeup, and publication-busy retry
capabilities to the `subactor/autonom` dispatch binding.

## Acceptance criteria

- [ ] AC-01: Scope is approved by a human owner.
- [x] AC-02: Section 10.5 names both GitHub Actions and OneDev wakeup sources,
  `PUBLICATION_REPOSITORY_BUSY` bounded retry, and the registry refresh command.
- [x] AC-03: The profile dispatch binding declares the three capabilities and
  the registry DSL/script contracts; the profile docs test covers them.

## Evidence

- `python -m pytest -q tests/test_autonomy_profile_docs.py`
- `python -m pytest -q tests`
