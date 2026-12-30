# Ticket 043: Hold the full waiting notice and consent past its date

- **ID**: ticket-043
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Real tickets carry a longer waiting notice than the placeholder list knows, so it
passed as a success criterion (#59). The `intake` command never compared
`consent.expiresAt` with the time, so it admitted consent past its date (#58).
Close both gaps without new reason codes.

## Acceptance criteria

- [x] AC-01: Both real forms of the notice give `needs_input` / `MISSING_SUCCESS_CRITERIA`; a criterion that only mentions the words is admitted.
- [x] AC-02: `intake` rejects consent past its date, now or at the time given with `--at`.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
