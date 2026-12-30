"""Autonomous coding ticket admission contract and deterministic intake checker."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from autonomous_ticket_intake_rules import (
    ESCAPING_SCOPE,
    EXPIRED_CONSENT,
    INVALID_CONSENT,
    INVALID_GOAL,
    INVALID_METADATA,
    INVALID_MISSING_INPUTS,
    INVALID_ROUTE_OPERATION,
    INVALID_ROUTE_TYPE,
    INVALID_SCOPE,
    INVALID_SUCCESS_CRITERIA,
    MISSING_CONSENT,
    MISSING_GOAL,
    MISSING_INPUT_FIELD_CODES,
    MISSING_REPOSITORY,
    MISSING_ROUTE,
    MISSING_ROUTE_EXECUTOR,
    MISSING_ROUTE_OPERATION,
    MISSING_SCHEMA,
    MISSING_SCOPE,
    MISSING_SUCCESS_CRITERIA,
    MISSING_TICKET_ID,
    PLACEHOLDER_CRITERIA,
    REVOKED_CONSENT,
    ROOT_KEYS,
    SYNTHETIC_PAYLOAD_UNBOUND,
    UNBOUNDED_SCOPE,
    UNKNOWN_FIELD,
    UNSUPPORTED_EXECUTOR,
    UNSUPPORTED_OPERATION,
    check_closed_keys,
    is_placeholder_criterion,
    validate_consent,
    validate_criteria,
    validate_goal_and_scope,
    validate_missing_inputs,
    validate_route,
)
from autonomy_constants import (
    POLICY,
    REPOSITORY_RE,
    SYNTAX,
    Finding,
    StrictJsonError,
    safe_read_json,
)

CANONICAL_SCHEMA = "wellmanifest.autonomy/autonomous-ticket-intake/v1"
COMPAT_SCHEMA = "wellmanifest.autonomy/ticket-intake/v1"
INTAKE_SCHEMAS = frozenset({CANONICAL_SCHEMA, COMPAT_SCHEMA})

TICKET_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{1,127}$")

DEFAULT_SUPPORTED_OPERATIONS = frozenset({
    "code_implementation",
    "ticket_execution",
    "autonomous_coding",
})
DEFAULT_SUPPORTED_EXECUTORS = frozenset({
    "subactor-coding-agent",
    "semcod-planfile",
    "heyasa-coding-executor",
    "wellman-coding-agent",
})
DEFAULT_SUPPORTED_CAPABILITIES: dict[str, frozenset[str]] = {
    executor: DEFAULT_SUPPORTED_OPERATIONS for executor in DEFAULT_SUPPORTED_EXECUTORS
}

DECISION_ADMITTED = "admitted"
DECISION_NEEDS_INPUT = "needs_input"
DECISION_REJECTED = "rejected"

INVALID_TICKET_ID = "INVALID_TICKET_ID"
INVALID_REVISION = "INVALID_REVISION"
INVALID_REPOSITORY = "INVALID_REPOSITORY"
INVALID_DOCUMENT_STRUCTURE = "INVALID_DOCUMENT_STRUCTURE"
UNKNOWN_SCHEMA = "UNKNOWN_SCHEMA"

_REJECTION_REASONS = frozenset({
    INVALID_DOCUMENT_STRUCTURE,
    MISSING_SCHEMA,
    UNKNOWN_SCHEMA,
    UNKNOWN_FIELD,
    INVALID_TICKET_ID,
    INVALID_REVISION,
    INVALID_REPOSITORY,
    INVALID_ROUTE_TYPE,
    UNSUPPORTED_EXECUTOR,
    INVALID_ROUTE_OPERATION,
    UNSUPPORTED_OPERATION,
    SYNTHETIC_PAYLOAD_UNBOUND,
    INVALID_GOAL,
    INVALID_SCOPE,
    UNBOUNDED_SCOPE,
    ESCAPING_SCOPE,
    INVALID_SUCCESS_CRITERIA,
    INVALID_METADATA,
    INVALID_MISSING_INPUTS,
    EXPIRED_CONSENT,
    REVOKED_CONSENT,
    INVALID_CONSENT,
})

FIELD_OWNERSHIP: dict[str, str] = {
    "ticketId": "wellmanifest/ticket-lifecycle",
    "revision": "wellmanifest/ticket-lifecycle",
    "repository": "wellmanifest/new-project",
    "route": "wellmanifest/autonomy",
    "route.executor": "wellmanifest/autonomy",
    "route.operation": "wellmanifest/autonomy",
    "goal": "wellmanifest/goal",
    "scope": "wellmanifest/new-project",
    "successCriteria": "wellmanifest/new-project",
    "consent": "wellmanifest/autonomy",
}

# A draft plan proposes the scope that the consent is then given for.
DRAFT_PLAN_GAPS = frozenset({MISSING_SCOPE, MISSING_CONSENT})

__all__ = [
    "CANONICAL_SCHEMA",
    "COMPAT_SCHEMA",
    "DECISION_ADMITTED",
    "DECISION_NEEDS_INPUT",
    "DECISION_REJECTED",
    "DEFAULT_SUPPORTED_CAPABILITIES",
    "DEFAULT_SUPPORTED_EXECUTORS",
    "DEFAULT_SUPPORTED_OPERATIONS",
    "ESCAPING_SCOPE",
    "EXPIRED_CONSENT",
    "FIELD_OWNERSHIP",
    "INTAKE_SCHEMAS",
    "INVALID_CONSENT",
    "INVALID_DOCUMENT_STRUCTURE",
    "INVALID_GOAL",
    "INVALID_METADATA",
    "INVALID_MISSING_INPUTS",
    "INVALID_REPOSITORY",
    "INVALID_REVISION",
    "INVALID_ROUTE_OPERATION",
    "INVALID_ROUTE_TYPE",
    "INVALID_SCOPE",
    "INVALID_SUCCESS_CRITERIA",
    "INVALID_TICKET_ID",
    "MISSING_CONSENT",
    "MISSING_GOAL",
    "MISSING_INPUT_FIELD_CODES",
    "MISSING_REPOSITORY",
    "MISSING_ROUTE",
    "MISSING_ROUTE_EXECUTOR",
    "MISSING_ROUTE_OPERATION",
    "MISSING_SCHEMA",
    "MISSING_SCOPE",
    "MISSING_SUCCESS_CRITERIA",
    "MISSING_TICKET_ID",
    "PLACEHOLDER_CRITERIA",
    "REVOKED_CONSENT",
    "SYNTHETIC_PAYLOAD_UNBOUND",
    "UNBOUNDED_SCOPE",
    "UNKNOWN_FIELD",
    "UNKNOWN_SCHEMA",
    "UNSUPPORTED_EXECUTOR",
    "UNSUPPORTED_OPERATION",
    "IntakeDecision",
    "admit_ticket",
    "is_placeholder_criterion",
    "load_and_admit_ticket",
    "run_intake_cli",
    "validate_intake_document",
]


@dataclass(frozen=True)
class IntakeDecision:
    admitted: bool
    ticket_id: str | None
    revision: int
    decision: str
    reasons: tuple[str, ...]
    missing_fields: tuple[str, ...]
    field_owners: dict[str, str]
    route: dict[str, Any] | None
    fingerprint: str
    draft_plan_allowed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "admitted": self.admitted,
            "ticketId": self.ticket_id,
            "revision": self.revision,
            "decision": self.decision,
            "reasons": list(self.reasons),
            "missingFields": list(self.missing_fields),
            "fieldOwners": dict(self.field_owners),
            "route": self.route,
            "fingerprint": self.fingerprint,
            "draftPlanAllowed": self.draft_plan_allowed,
        }


def _compute_fingerprint(data: Any) -> str:
    try:
        normalized = json.dumps(data, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError):
        normalized = repr(data)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _resolve_capabilities(
    supported_executors: frozenset[str] | set[str] | None,
    supported_capabilities: Mapping[str, Iterable[str]] | None,
) -> dict[str, frozenset[str]]:
    if supported_capabilities is not None:
        return {k: frozenset(v) for k, v in supported_capabilities.items()}
    if supported_executors is not None:
        return {executor: DEFAULT_SUPPORTED_OPERATIONS for executor in supported_executors}
    return dict(DEFAULT_SUPPORTED_CAPABILITIES)


def admit_ticket(
    document: Any,
    *,
    supported_executors: frozenset[str] | set[str] | None = None,
    supported_capabilities: Mapping[str, Iterable[str]] | None = None,
    at: datetime | None = None,
) -> IntakeDecision:
    """Evaluate an autonomous coding ticket intake document without side effects."""
    fingerprint = _compute_fingerprint(document)
    capabilities = _resolve_capabilities(supported_executors, supported_capabilities)

    if not isinstance(document, dict):
        return IntakeDecision(
            admitted=False,
            ticket_id=None,
            revision=1,
            decision=DECISION_REJECTED,
            reasons=(INVALID_DOCUMENT_STRUCTURE,),
            missing_fields=("document",),
            field_owners={"document": "wellmanifest/autonomy"},
            route=None,
            fingerprint=fingerprint,
            draft_plan_allowed=False,
        )

    reasons: list[str] = []
    missing_fields: list[str] = []
    check_closed_keys(document, ROOT_KEYS, reasons)

    schema = document.get("schema")
    if (
        "schema" not in document
        or schema is None
        or (isinstance(schema, str) and not schema.strip())
    ):
        reasons.append(MISSING_SCHEMA)
        missing_fields.append("schema")
    elif not isinstance(schema, str) or schema not in INTAKE_SCHEMAS:
        reasons.append(UNKNOWN_SCHEMA)

    raw_tid = document.get("ticketId")
    ticket_id: str | None = None
    if raw_tid is None or (isinstance(raw_tid, str) and not raw_tid.strip()):
        reasons.append(MISSING_TICKET_ID)
        missing_fields.append("ticketId")
    elif not isinstance(raw_tid, str) or not TICKET_ID_RE.fullmatch(raw_tid):
        reasons.append(INVALID_TICKET_ID)
    else:
        ticket_id = raw_tid

    revision = 1
    if "revision" in document:
        raw_revision = document.get("revision")
        if type(raw_revision) is int and raw_revision >= 1:
            revision = raw_revision
        else:
            reasons.append(INVALID_REVISION)

    raw_repo = document.get("repository")
    if raw_repo is None or (isinstance(raw_repo, str) and not raw_repo.strip()):
        reasons.append(MISSING_REPOSITORY)
        missing_fields.append("repository")
    elif not isinstance(raw_repo, str) or not REPOSITORY_RE.fullmatch(raw_repo):
        reasons.append(INVALID_REPOSITORY)
        missing_fields.append("repository")

    route_obj = validate_route(document.get("route"), capabilities, reasons, missing_fields)
    validate_goal_and_scope(document, reasons, missing_fields)
    validate_criteria(document.get("successCriteria"), reasons, missing_fields)

    if "metadata" in document and not isinstance(document["metadata"], dict):
        reasons.append(INVALID_METADATA)
        missing_fields.append("metadata")
    if "missingInputs" in document:
        validate_missing_inputs(document["missingInputs"], reasons, missing_fields)
    validate_consent(document.get("consent"), reasons, missing_fields, at=at)

    sorted_reasons = tuple(sorted(set(reasons)))
    sorted_missing = tuple(sorted(set(missing_fields)))

    if not sorted_reasons:
        admitted, decision = True, DECISION_ADMITTED
    elif any(reason in _REJECTION_REASONS for reason in sorted_reasons):
        admitted, decision = False, DECISION_REJECTED
    else:
        admitted, decision = False, DECISION_NEEDS_INPUT

    draft_plan_allowed = admitted or (
        decision == DECISION_NEEDS_INPUT and set(sorted_reasons) <= DRAFT_PLAN_GAPS
    )
    return IntakeDecision(
        admitted=admitted,
        ticket_id=ticket_id,
        revision=revision,
        decision=decision,
        reasons=sorted_reasons,
        missing_fields=sorted_missing,
        field_owners=dict(FIELD_OWNERSHIP),
        route=route_obj,
        fingerprint=fingerprint,
        draft_plan_allowed=draft_plan_allowed,
    )


def validate_intake_document(
    document: Any, path: str = "$", *, at: datetime | None = None
) -> list[Finding]:
    """Adapt intake admission evaluation into standard Finding records."""
    decision = admit_ticket(document, at=at)
    if decision.admitted:
        return []
    findings: list[Finding] = []
    for reason in decision.reasons:
        field_path = path
        if any(tok in reason for tok in ("ROUTE", "EXECUTOR", "OPERATION", "SYNTHETIC")):
            field_path = f"{path}.route"
        elif "REPOSITORY" in reason:
            field_path = f"{path}.repository"
        elif "GOAL" in reason:
            field_path = f"{path}.goal"
        elif "SCOPE" in reason:
            field_path = f"{path}.scope"
        elif "SUCCESS" in reason:
            field_path = f"{path}.successCriteria"
        elif "TICKET" in reason:
            field_path = f"{path}.ticketId"
        elif "REVISION" in reason:
            field_path = f"{path}.revision"
        elif "SCHEMA" in reason:
            field_path = f"{path}.schema"
        elif "METADATA" in reason:
            field_path = f"{path}.metadata"
        elif "MISSING_INPUTS" in reason:
            field_path = f"{path}.missingInputs"
        elif "CONSENT" in reason:
            field_path = f"{path}.consent"
        code = (
            SYNTAX
            if reason in {INVALID_DOCUMENT_STRUCTURE, MISSING_SCHEMA, UNKNOWN_SCHEMA, UNKNOWN_FIELD}
            else POLICY
        )
        findings.append(
            Finding(
                code=code,
                path=field_path,
                message=f"admission rejected: {reason}",
                severity="error",
            )
        )
    return sorted(findings, key=lambda f: (f.code, f.path, f.message))


def load_and_admit_ticket(
    path: Path | str,
    *,
    supported_executors: frozenset[str] | set[str] | None = None,
    supported_capabilities: Mapping[str, Iterable[str]] | None = None,
    at: datetime | None = None,
) -> IntakeDecision:
    p = Path(path)
    try:
        _, doc = safe_read_json(p)
    except StrictJsonError as err:
        return IntakeDecision(
            admitted=False,
            ticket_id=None,
            revision=1,
            decision=DECISION_REJECTED,
            reasons=(INVALID_DOCUMENT_STRUCTURE,),
            missing_fields=("document",),
            field_owners={"document": "wellmanifest/autonomy"},
            route=None,
            fingerprint=_compute_fingerprint(str(err)),
            draft_plan_allowed=False,
        )
    return admit_ticket(
        doc,
        supported_executors=supported_executors,
        supported_capabilities=supported_capabilities,
        at=at,
    )


def run_intake_cli(
    paths: list[Path],
    fmt: str,
    iter_paths_fn: Callable[[list[Path]], Iterable[Path]],
    *,
    at: datetime | None = None,
) -> int:
    """Print one decision per path; consent dates are compared with ``at`` or now."""
    at = at or datetime.now(UTC)
    failed = False
    for path in iter_paths_fn(paths):
        decision = load_and_admit_ticket(path, at=at)
        if fmt == "json":
            print(json.dumps(decision.to_dict(), sort_keys=True))
        else:
            status_str = "PASS" if decision.admitted else "REJECT"
            reasons_str = f" [{', '.join(decision.reasons)}]" if decision.reasons else ""
            print(f"{status_str} {path.as_posix()}: {decision.decision}{reasons_str}")
        if not decision.admitted:
            failed = True
    return 1 if failed else 0
