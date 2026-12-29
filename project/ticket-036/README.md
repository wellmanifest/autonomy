# Ticket 036: Add read-only DockURI catalog manifest and live invocation tests for Autonomy

- **ID**: ticket-036
- **Owner**: antigravity
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-29
- **Authorization**: `SESSION_EXECUTION_AUTHORIZATION` (Atlas r6.56 `kontynuuj, wykorzystuj cotutorial do dzialan operacyjnych`)

## Goal and scope

Add a closed, catalog-only, zero-authority DockURI v1 manifest
(`profiles/dockuri.json`) declaring 7 globally unique read-only/pure operations
over `src/autonomy_check.py` and `src/continuation_check.py`, and zero-skip
live invocation tests (`tests/test_dockuri_manifest.py`) exercising all 7/7
operations.

## Acceptance criteria

- [ ] AC-01: `profiles/dockuri.json` parses strictly, declares 7 globally unique `proc://wellmanifest-autonomy/*/v1` read-only/pure operations with closed `inputSchema` and `grants_execution_authority: false`.
- [ ] AC-02: `tests/test_dockuri_manifest.py` verifies secret-freedom, parameter-name parity, and 7/7 live read-only/synthetic invocations with zero skips and zero `ruff` errors; all existing tests and `src/autonomy_check.py self-test` pass.
- [ ] AC-03: `./project/governance-check.sh` reports `GOV-PASS` and native `wellman cotutorial run fleet-check` produces a verified read-only receipt.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
