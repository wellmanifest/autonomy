# Ticket 034: Migrate examples/dsl-manifest.json lock to DSL c9b44856

- **ID**: ticket-034
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-25

## Goal and scope

Scope task `wellmanifest/autonomy/manifest-migration-01`.
Atomically update `standardsLock.entries[wellmanifest.dsl]` in `examples/dsl-manifest.json`
from `b7d0595c95e5abbb48ebfdbdae0bc6d43c6f82f4` (which rejects `llm.decisionProtocol`
as `additionalProperties`) to `c9b44856168e80a0738342d0551c0f2ff64012c2`, and update
`contracts[0].digest` to `sha256:e64b59c27c6ae20b7a889b03a33eddaab80c29d93492ac838bd6e06e6a74cf15`
(matching `git show` and live `https://wellmanifest.com/schemas/dsl-manifest/v1`).
Also refresh the stale `src/autonomy_liveness_shapes.py` artifact digest reported by
`dsl_check.py validate` (`ce1c04be...` -> `69f1384b40f3fb4acfc6b4257a23c34e4033e8262476b55fc64f1be4fa835293`).

## Acceptance criteria

- [x] AC-01: `standardsLock.entries[wellmanifest.dsl].revision` and `contracts[0].digest` updated atomically to `c9b44856168e80a0738342d0551c0f2ff64012c2` / `sha256:e64b59c27c6ae20b7a889b03a33eddaab80c29d93492ac838bd6e06e6a74cf15`.
- [x] AC-02: `jsonschema` Draft 2020-12 passes against `c9b44856`; `dsl_check.py validate examples/dsl-manifest.json` passes.
- [x] AC-03: `autonomy_check.py`, `unittest`, and `./project/governance-check.sh --actor agent` pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
