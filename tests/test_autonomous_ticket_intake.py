"""Conformance tests for autonomous coding ticket intake and admission contract."""

from __future__ import annotations

import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from autonomous_ticket_intake import (  # noqa: E402
    CANONICAL_SCHEMA,
    COMPAT_SCHEMA,
    DECISION_ADMITTED,
    DECISION_NEEDS_INPUT,
    DECISION_REJECTED,
    ESCAPING_SCOPE,
    FIELD_OWNERSHIP,
    INVALID_DOCUMENT_STRUCTURE,
    INVALID_REPOSITORY,
    INVALID_REVISION,
    INVALID_ROUTE_OPERATION,
    INVALID_ROUTE_TYPE,
    INVALID_SUCCESS_CRITERIA,
    INVALID_TICKET_ID,
    MISSING_GOAL,
    MISSING_REPOSITORY,
    MISSING_ROUTE,
    MISSING_ROUTE_EXECUTOR,
    MISSING_ROUTE_OPERATION,
    MISSING_SCOPE,
    MISSING_SUCCESS_CRITERIA,
    MISSING_TICKET_ID,
    SYNTHETIC_PAYLOAD_UNBOUND,
    UNBOUNDED_SCOPE,
    UNKNOWN_SCHEMA,
    UNSUPPORTED_EXECUTOR,
    UNSUPPORTED_OPERATION,
    admit_ticket,
    load_and_admit_ticket,
    validate_intake_document,
)
from autonomy_check import main as autonomy_check_main  # noqa: E402
from autonomy_check import validate_document  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class AutonomousTicketIntakeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.valid_ticket: dict = {
            "schema": CANONICAL_SCHEMA,
            "ticketId": "PLF-4501",
            "revision": 1,
            "repository": "wellmanifest/autonomy",
            "route": {
                "executor": "subactor-coding-agent",
                "operation": "code_implementation",
            },
            "goal": {
                "title": "Implement autonomous ticket admission checker",
                "description": "Validate intake documents before dispatch.",
            },
            "scope": {
                "allowedPaths": [
                    "schemas/autonomous-ticket-intake.schema.json",
                    "src/autonomous_ticket_intake.py",
                    "src/autonomy_check.py",
                    "tests/test_autonomous_ticket_intake.py",
                ]
            },
            "successCriteria": [
                "AC-01: Valid fixture passes admission",
                {"id": "AC-02", "description": "Invalid scope and operations fail closed"},
            ],
        }

    def test_schema_is_draft_2020_12_and_validates_ticket(self) -> None:
        schema_path = ROOT / "schemas" / "autonomous-ticket-intake.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertFalse(schema["additionalProperties"])
        props = schema["properties"]
        self.assertIn("wellmanifest/ticket-lifecycle", props["ticketId"]["description"])
        self.assertIn("wellmanifest/new-project", props["repository"]["description"])
        self.assertIn("wellmanifest/autonomy", props["route"]["description"])
        self.assertIn("wellmanifest/goal", props["goal"]["description"])
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return
        validator = Draft202012Validator(schema)
        validator.validate(self.valid_ticket)
        bad = copy.deepcopy(self.valid_ticket)
        bad["unexpected"] = True
        self.assertFalse(validator.is_valid(bad))

    def test_valid_ticket_variants_are_admitted(self) -> None:
        res = admit_ticket(self.valid_ticket)
        self.assertTrue(res.admitted)
        self.assertEqual(res.decision, DECISION_ADMITTED)
        self.assertEqual(res.reasons, ())
        self.assertEqual(res.missing_fields, ())
        self.assertEqual(res.field_owners, FIELD_OWNERSHIP)

        compact = {
            "schema": COMPAT_SCHEMA,
            "ticketId": "PLF-4502",
            "repository": "semcod/planfile",
            "route": {"executor": "semcod-planfile", "operation": "ticket_execution"},
            "goal": "Validate intake before dispatch",
            "scope": ["src/intake.py", "tests/test_intake.py"],
            "successCriteria": ["All tests pass"],
        }
        self.assertTrue(admit_ticket(compact).admitted)

    def test_missing_inputs_return_needs_input_with_owners(self) -> None:
        res = admit_ticket({"schema": CANONICAL_SCHEMA})
        self.assertFalse(res.admitted)
        self.assertEqual(res.decision, DECISION_NEEDS_INPUT)
        self.assertEqual(
            set(res.reasons),
            {
                MISSING_TICKET_ID,
                MISSING_REPOSITORY,
                MISSING_ROUTE,
                MISSING_GOAL,
                MISSING_SCOPE,
                MISSING_SUCCESS_CRITERIA,
            },
        )
        self.assertIn("ticketId", res.missing_fields)
        self.assertIn("repository", res.missing_fields)
        self.assertIn("route", res.missing_fields)

    def test_known_executor_with_unregistered_operation_is_rejected(self) -> None:
        doc = copy.deepcopy(self.valid_ticket)
        doc["route"] = {"executor": "subactor-coding-agent", "operation": "delete_production_db"}
        res = admit_ticket(doc)
        self.assertFalse(res.admitted)
        self.assertEqual(res.decision, DECISION_REJECTED)
        self.assertIn(UNSUPPORTED_OPERATION, res.reasons)
        self.assertIn("route.operation", res.missing_fields)

    def test_unknown_executor_and_synthetic_unbound_routes_are_rejected(self) -> None:
        doc = copy.deepcopy(self.valid_ticket)
        doc["route"] = {"executor": "mystery-agent", "operation": "code_implementation"}
        self.assertIn(UNSUPPORTED_EXECUTOR, admit_ticket(doc).reasons)

        doc["route"] = "proc://synthetic/unregistered/v1"
        res_str = admit_ticket(doc)
        self.assertEqual(res_str.decision, DECISION_REJECTED)
        self.assertIn(INVALID_ROUTE_TYPE, res_str.reasons)
        self.assertIn(SYNTHETIC_PAYLOAD_UNBOUND, res_str.reasons)

        doc["route"] = {"executor": "subactor-coding-agent"}
        res_no_op = admit_ticket(doc)
        self.assertEqual(res_no_op.decision, DECISION_REJECTED)
        self.assertIn(MISSING_ROUTE_OPERATION, res_no_op.reasons)
        self.assertIn(SYNTHETIC_PAYLOAD_UNBOUND, res_no_op.reasons)

        doc["route"] = {"executor": "subactor-coding-agent", "operation": "   "}
        self.assertIn(INVALID_ROUTE_OPERATION, admit_ticket(doc).reasons)

        doc["route"] = {
            "executor": "subactor-coding-agent",
            "operation": "code_implementation",
            "parameters": ["not-a-dict"],
        }
        self.assertIn(INVALID_ROUTE_TYPE, admit_ticket(doc).reasons)

    def test_unbounded_and_escaping_scopes_validate_every_path(self) -> None:
        for whole_repo in ("*", "**", "**/*", ".", "./", "./*", "**/foo.py"):
            with self.subTest(whole_repo=whole_repo):
                doc = copy.deepcopy(self.valid_ticket)
                doc["scope"] = [whole_repo]
                res = admit_ticket(doc)
                self.assertEqual(res.decision, DECISION_REJECTED)
                self.assertIn(UNBOUNDED_SCOPE, res.reasons)

        for bad_path in (
            "../escape",
            "src/../../etc/passwd",
            "/etc/passwd",
            "~/secret",
            "C:\\tmp\\a",
            "src/a\x00b",
        ):
            with self.subTest(bad_path=bad_path):
                doc = copy.deepcopy(self.valid_ticket)
                doc["scope"] = [bad_path]
                res = admit_ticket(doc)
                self.assertEqual(res.decision, DECISION_REJECTED)
                self.assertIn(ESCAPING_SCOPE, res.reasons)

        # Mixed valid + invalid lists prove EVERY path is validated.
        mixed_unbounded = copy.deepcopy(self.valid_ticket)
        mixed_unbounded["scope"] = ["src/ok.py", "**"]
        self.assertIn(UNBOUNDED_SCOPE, admit_ticket(mixed_unbounded).reasons)

        mixed_escape = copy.deepcopy(self.valid_ticket)
        mixed_escape["scope"] = {"allowedPaths": ["src/ok.py", "../escape"]}
        self.assertIn(ESCAPING_SCOPE, admit_ticket(mixed_escape).reasons)

        bad_forbidden = copy.deepcopy(self.valid_ticket)
        bad_forbidden["scope"] = {"allowedPaths": ["src/ok.py"], "forbiddenPaths": ["../bad"]}
        self.assertIn(ESCAPING_SCOPE, admit_ticket(bad_forbidden).reasons)

    def test_invalid_scalar_fields_and_criteria_fail_closed(self) -> None:
        self.assertEqual(admit_ticket("not-a-dict").reasons, (INVALID_DOCUMENT_STRUCTURE,))

        bad_schema = {**self.valid_ticket, "schema": "unknown/v9"}
        self.assertIn(UNKNOWN_SCHEMA, admit_ticket(bad_schema).reasons)

        bad_tid = {**self.valid_ticket, "ticketId": "!bad"}
        self.assertIn(INVALID_TICKET_ID, admit_ticket(bad_tid).reasons)

        for bad_rev in (0, -1, True, "1"):
            with self.subTest(bad_rev=bad_rev):
                res = admit_ticket({**self.valid_ticket, "revision": bad_rev})
                self.assertIn(INVALID_REVISION, res.reasons)
                self.assertEqual(res.decision, DECISION_REJECTED)

        bad_repo = {**self.valid_ticket, "repository": "not-owner-repo"}
        self.assertIn(INVALID_REPOSITORY, admit_ticket(bad_repo).reasons)

        bad_criteria = {**self.valid_ticket, "successCriteria": ["AC-01: ok", "   "]}
        res_crit = admit_ticket(bad_criteria)
        self.assertEqual(res_crit.decision, DECISION_REJECTED)
        self.assertIn(INVALID_SUCCESS_CRITERIA, res_crit.reasons)

    def test_idempotent_replay_and_same_ticket_id_correction(self) -> None:
        incomplete = {
            "schema": CANONICAL_SCHEMA,
            "ticketId": "PLF-9001",
            "revision": 1,
            "repository": "wellmanifest/autonomy",
            "route": {"executor": "subactor-coding-agent"},
        }
        first = admit_ticket(incomplete)
        second = admit_ticket(incomplete)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertFalse(first.admitted)

        corrected = copy.deepcopy(self.valid_ticket)
        corrected["ticketId"] = "PLF-9001"
        corrected["revision"] = 2
        res_corr = admit_ticket(corrected)
        self.assertTrue(res_corr.admitted)
        self.assertEqual(res_corr.ticket_id, "PLF-9001")
        self.assertEqual(res_corr.revision, 2)

        # Also passes when revision is preserved on correction
        corrected_same_rev = copy.deepcopy(corrected)
        corrected_same_rev["revision"] = 1
        self.assertTrue(admit_ticket(corrected_same_rev).admitted)

    def test_validate_document_dispatch_and_intake_cli(self) -> None:
        self.assertEqual(validate_document(self.valid_ticket), [])
        self.assertTrue(validate_intake_document({"schema": CANONICAL_SCHEMA}))

        with tempfile.TemporaryDirectory() as tmp:
            ok_path = Path(tmp) / "ok.json"
            bad_path = Path(tmp) / "bad.json"
            ok_path.write_text(json.dumps(self.valid_ticket), encoding="utf-8")
            bad = copy.deepcopy(self.valid_ticket)
            bad["route"]["operation"] = "unknown_op"
            bad_path.write_text(json.dumps(bad), encoding="utf-8")

            self.assertTrue(load_and_admit_ticket(ok_path).admitted)

            buf_ok = io.StringIO()
            with redirect_stdout(buf_ok):
                rc_ok = autonomy_check_main(["intake", "--format", "json", str(ok_path)])
            self.assertEqual(rc_ok, 0)
            payload_ok = json.loads(buf_ok.getvalue())
            self.assertTrue(payload_ok["admitted"])
            self.assertEqual(payload_ok["decision"], DECISION_ADMITTED)

            buf_bad = io.StringIO()
            with redirect_stdout(buf_bad):
                rc_bad = autonomy_check_main(["intake", "--format", "text", str(bad_path)])
            self.assertEqual(rc_bad, 1)
            self.assertIn(UNSUPPORTED_OPERATION, buf_bad.getvalue())

            # Invalid JSON file fails closed cleanly
            broken = Path(tmp) / "broken.json"
            broken.write_text("{bad json", encoding="utf-8")
            self.assertIn(INVALID_DOCUMENT_STRUCTURE, load_and_admit_ticket(broken).reasons)

    def test_missing_route_executor_detected(self) -> None:
        doc = copy.deepcopy(self.valid_ticket)
        doc["route"] = {"operation": "code_implementation"}
        self.assertIn(MISSING_ROUTE_EXECUTOR, admit_ticket(doc).reasons)


if __name__ == "__main__":
    unittest.main()
