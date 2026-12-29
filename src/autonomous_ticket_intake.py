"""Autonomous coding ticket admission contract and deterministic intake checker."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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

MISSING_TICKET_ID = "MISSING_TICKET_ID"
INVALID_TICKET_ID = "INVALID_TICKET_ID"
INVALID_REVISION = "INVALID_REVISION"
MISSING_REPOSITORY = "MISSING_REPOSITORY"
INVALID_REPOSITORY = "INVALID_REPOSITORY"
MISSING_ROUTE = "MISSING_ROUTE"
INVALID_ROUTE_TYPE = "INVALID_ROUTE_TYPE"
MISSING_ROUTE_EXECUTOR = "MISSING_ROUTE_EXECUTOR"
UNSUPPORTED_EXECUTOR = "UNSUPPORTED_EXECUTOR"
MISSING_ROUTE_OPERATION = "MISSING_ROUTE_OPERATION"
INVALID_ROUTE_OPERATION = "INVALID_ROUTE_OPERATION"
UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"
SYNTHETIC_PAYLOAD_UNBOUND = "SYNTHETIC_PAYLOAD_UNBOUND"
MISSING_GOAL = "MISSING_GOAL"
MISSING_SCOPE = "MISSING_SCOPE"
UNBOUNDED_SCOPE = "UNBOUNDED_SCOPE"
ESCAPING_SCOPE = "ESCAPING_SCOPE"
MISSING_SUCCESS_CRITERIA = "MISSING_SUCCESS_CRITERIA"
INVALID_SUCCESS_CRITERIA = "INVALID_SUCCESS_CRITERIA"
INVALID_DOCUMENT_STRUCTURE = "INVALID_DOCUMENT_STRUCTURE"
UNKNOWN_SCHEMA = "UNKNOWN_SCHEMA"

_REJECTION_REASONS = frozenset({
    INVALID_DOCUMENT_STRUCTURE,
    UNKNOWN_SCHEMA,
    INVALID_TICKET_ID,
    INVALID_REVISION,
    INVALID_REPOSITORY,
    INVALID_ROUTE_TYPE,
    UNSUPPORTED_EXECUTOR,
    INVALID_ROUTE_OPERATION,
    UNSUPPORTED_OPERATION,
    SYNTHETIC_PAYLOAD_UNBOUND,
    UNBOUNDED_SCOPE,
    ESCAPING_SCOPE,
    INVALID_SUCCESS_CRITERIA,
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
}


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


def _classify_scope_path(entry: Any) -> str | None:
    if not isinstance(entry, str):
        return UNBOUNDED_SCOPE
    raw = entry.strip()
    if not raw:
        return UNBOUNDED_SCOPE
    if "\x00" in raw:
        return ESCAPING_SCOPE
    if raw.startswith(("/", "\\", "~")):
        return ESCAPING_SCOPE
    if len(raw) >= 2 and raw[1] == ":" and raw[0].isalpha():
        return ESCAPING_SCOPE
    segments = [seg for seg in re.split(r"[/\\]+", raw) if seg != ""]
    if any(seg == ".." for seg in segments):
        return ESCAPING_SCOPE
    norm = raw.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    norm = norm.rstrip("/")
    if norm in {"", ".", "*", "**", "**/*"}:
        return UNBOUNDED_SCOPE
    if norm.startswith("**/"):
        return UNBOUNDED_SCOPE
    return None


def _validate_path_list(
    paths: Any,
    reasons: list[str],
    missing_fields: list[str],
    *,
    allow_empty: bool = False,
) -> None:
    if not isinstance(paths, list):
        reasons.append(UNBOUNDED_SCOPE)
        missing_fields.append("scope")
        return
    if not paths:
        if not allow_empty:
            reasons.append(MISSING_SCOPE)
            missing_fields.append("scope")
        return
    saw_issue = False
    for entry in paths:
        issue = _classify_scope_path(entry)
        if issue is not None:
            reasons.append(issue)
            saw_issue = True
    if saw_issue:
        missing_fields.append("scope")


def _is_valid_criterion(item: Any) -> bool:
    if isinstance(item, str):
        return bool(item.strip())
    if isinstance(item, dict):
        cid = item.get("id")
        desc = item.get("description")
        return (
            isinstance(cid, str)
            and bool(cid.strip())
            and isinstance(desc, str)
            and bool(desc.strip())
        )
    return False


def _add_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def admit_ticket(
    document: Any,
    *,
    supported_executors: frozenset[str] | set[str] | None = None,
    supported_capabilities: Mapping[str, Iterable[str]] | None = None,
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
        )

    reasons: list[str] = []
    missing_fields: list[str] = []

    schema = document.get("schema")
    if schema is not None and schema not in INTAKE_SCHEMAS:
        reasons.append(UNKNOWN_SCHEMA)

    raw_tid = document.get("ticketId") or document.get("ticket_id") or document.get("ticket")
    ticket_id: str | None = None
    if raw_tid is None or (isinstance(raw_tid, str) and not raw_tid.strip()):
        reasons.append(MISSING_TICKET_ID)
        missing_fields.append("ticketId")
    elif not isinstance(raw_tid, str) or not TICKET_ID_RE.fullmatch(raw_tid.strip()):
        reasons.append(INVALID_TICKET_ID)
    else:
        ticket_id = raw_tid.strip()

    if "revision" not in document:
        revision = 1
    else:
        raw_revision = document.get("revision")
        if type(raw_revision) is int and raw_revision >= 1:
            revision = raw_revision
        else:
            revision = 1
            reasons.append(INVALID_REVISION)

    raw_repo = document.get("repository")
    if raw_repo is None or (isinstance(raw_repo, str) and not raw_repo.strip()):
        reasons.append(MISSING_REPOSITORY)
        missing_fields.append("repository")
    elif not isinstance(raw_repo, str) or not REPOSITORY_RE.fullmatch(raw_repo.strip()):
        reasons.append(INVALID_REPOSITORY)
        missing_fields.append("repository")

    raw_route = document.get("route")
    route_obj: dict[str, Any] | None = None
    if raw_route is None:
        reasons.append(MISSING_ROUTE)
        missing_fields.append("route")
    elif isinstance(raw_route, str):
        reasons.append(INVALID_ROUTE_TYPE)
        if "://" in raw_route or "/" in raw_route or ":" in raw_route:
            reasons.append(SYNTHETIC_PAYLOAD_UNBOUND)
        missing_fields.append("route")
    elif not isinstance(raw_route, dict):
        reasons.append(INVALID_ROUTE_TYPE)
        missing_fields.append("route")
    else:
        route_obj = dict(raw_route)
        if "parameters" in raw_route and not isinstance(raw_route["parameters"], dict):
            reasons.append(INVALID_ROUTE_TYPE)

        executor = raw_route.get("executor")
        exec_name: str | None = None
        if executor is None or (isinstance(executor, str) and not executor.strip()):
            reasons.append(MISSING_ROUTE_EXECUTOR)
            missing_fields.append("route.executor")
        elif not isinstance(executor, str) or executor.strip() not in capabilities:
            reasons.append(UNSUPPORTED_EXECUTOR)
            missing_fields.append("route.executor")
        else:
            exec_name = executor.strip()

        operation = raw_route.get("operation")
        if operation is None:
            reasons.append(MISSING_ROUTE_OPERATION)
            reasons.append(SYNTHETIC_PAYLOAD_UNBOUND)
            missing_fields.append("route.operation")
        elif not isinstance(operation, str) or not operation.strip():
            reasons.append(INVALID_ROUTE_OPERATION)
            missing_fields.append("route.operation")
        elif exec_name is not None and operation.strip() not in capabilities[exec_name]:
            reasons.append(UNSUPPORTED_OPERATION)
            missing_fields.append("route.operation")

    raw_goal = document.get("goal")
    if isinstance(raw_goal, str):
        if not raw_goal.strip():
            reasons.append(MISSING_GOAL)
            missing_fields.append("goal")
    elif isinstance(raw_goal, dict):
        title = raw_goal.get("title") or raw_goal.get("intent") or raw_goal.get("description")
        if not isinstance(title, str) or not title.strip():
            reasons.append(MISSING_GOAL)
            missing_fields.append("goal")
    else:
        reasons.append(MISSING_GOAL)
        missing_fields.append("goal")

    raw_scope = document.get("scope") if "scope" in document else document.get("allowedPaths")
    if raw_scope is None:
        reasons.append(MISSING_SCOPE)
        missing_fields.append("scope")
    elif isinstance(raw_scope, list):
        _validate_path_list(raw_scope, reasons, missing_fields)
    elif isinstance(raw_scope, dict):
        allowed = (
            raw_scope.get("allowedPaths")
            if "allowedPaths" in raw_scope
            else raw_scope.get("paths")
        )
        _validate_path_list(allowed, reasons, missing_fields)
        if "forbiddenPaths" in raw_scope:
            _validate_path_list(
                raw_scope["forbiddenPaths"], reasons, missing_fields, allow_empty=True
            )
    else:
        reasons.append(MISSING_SCOPE)
        missing_fields.append("scope")

    raw_criteria = (
        document.get("successCriteria")
        if "successCriteria" in document
        else document.get("acceptanceCriteria")
    )
    if not isinstance(raw_criteria, list) or not raw_criteria:
        reasons.append(MISSING_SUCCESS_CRITERIA)
        missing_fields.append("successCriteria")
    elif not all(_is_valid_criterion(item) for item in raw_criteria):
        reasons.append(INVALID_SUCCESS_CRITERIA)
        missing_fields.append("successCriteria")

    sorted_reasons = tuple(sorted(set(reasons)))
    unique_missing: list[str] = []
    for field in missing_fields:
        _add_unique(unique_missing, field)
    sorted_missing = tuple(sorted(unique_missing))

    if not sorted_reasons:
        admitted = True
        decision = DECISION_ADMITTED
    elif any(reason in _REJECTION_REASONS for reason in sorted_reasons):
        admitted = False
        decision = DECISION_REJECTED
    else:
        admitted = False
        decision = DECISION_NEEDS_INPUT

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
    )


def validate_intake_document(document: Any, path: str = "$") -> list[Finding]:
    """Adapt intake admission evaluation into standard Finding records."""
    decision = admit_ticket(document)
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
        code = SYNTAX if reason in {INVALID_DOCUMENT_STRUCTURE, UNKNOWN_SCHEMA} else POLICY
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
        )
    return admit_ticket(
        doc,
        supported_executors=supported_executors,
        supported_capabilities=supported_capabilities,
    )


def run_intake_cli(
    paths: list[Path],
    fmt: str,
    iter_paths_fn: Callable[[list[Path]], Iterable[Path]],
) -> int:
    failed = False
    for path in iter_paths_fn(paths):
        decision = load_and_admit_ticket(path)
        if fmt == "json":
            print(json.dumps(decision.to_dict(), sort_keys=True))
        else:
            status_str = "PASS" if decision.admitted else "REJECT"
            reasons_str = f" [{', '.join(decision.reasons)}]" if decision.reasons else ""
            print(f"{status_str} {path.as_posix()}: {decision.decision}{reasons_str}")
        if not decision.admitted:
            failed = True
    return 1 if failed else 0
