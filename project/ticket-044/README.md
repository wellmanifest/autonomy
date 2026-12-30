# Ticket 044: Hold tickets that state no execution consent

- **ID**: ticket-044
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-30

## Goal and scope

Fixes #61. The owner decided on 2026-12-30 that a label is not consent to
execute: it allows intake and a draft plan, and execution needs a separate
consent for the concrete plan and scope.

An absent `consent` is now `MISSING_CONSENT`. A `valid` status must name its
`grantId`. A missing consent does not stop a draft plan, because the plan
proposes the scope that the consent is given for. This replaces the draft-plan
row for missing consent that was suggested in #56.

## Acceptance criteria

- [x] AC-01: Absent, missing and unnamed consent give `needs_input` / `MISSING_CONSENT`; adding a scope does not change that.
- [x] AC-02: Schema, checker and section 8.1 agree, and all other rules keep their tests.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
