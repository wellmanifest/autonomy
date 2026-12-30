"""Conformance tests for autonomous coding ticket intake and admission contract."""

from __future__ import annotations

import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime
from pathlib import Path

SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import autonomous_ticket_intake as intake_mod  # noqa: E402
from autonomous_ticket_intake import (  # noqa: E402
    CANONICAL_SCHEMA,
    COMPAT_SCHEMA,
    DECISION_ADMITTED,
    DECISION_NEEDS_INPUT,
    DECISION_REJECTED,
    ESCAPING_SCOPE,
    EXPIRED_CONSENT,
    FIELD_OWNERSHIP,
    INVALID_CONSENT,
    INVALID_DOCUMENT_STRUCTURE,
    INVALID_GOAL,
    INVALID_METADATA,
    INVALID_MISSING_INPUTS,
    INVALID_REPOSITORY,
    INVALID_REVISION,
    INVALID_ROUTE_OPERATION,
    INVALID_ROUTE_TYPE,
    INVALID_SCOPE,
    INVALID_SUCCESS_CRITERIA,
    INVALID_TICKET_ID,
    MISSING_CONSENT,
    MISSING_GOAL,
    MISSING_REPOSITORY,
    MISSING_ROUTE,
    MISSING_ROUTE_EXECUTOR,
    MISSING_ROUTE_OPERATION,
    MISSING_SCHEMA,
    MISSING_SCOPE,
    MISSING_SUCCESS_CRITERIA,
    MISSING_TICKET_ID,
    REVOKED_CONSENT,
    SYNTHETIC_PAYLOAD_UNBOUND,
    UNBOUNDED_SCOPE,
    UNKNOWN_FIELD,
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

    def test_f4_strict_schema_alignment_rejects_aliases_and_unknown_fields(self) -> None:
        no_schema = {k: v for k, v in self.valid_ticket.items() if k != "schema"}
        res = admit_ticket(no_schema)
        self.assertEqual((res.decision, res.missing_fields), (DECISION_REJECTED, ("schema",)))
        self.assertIn(MISSING_SCHEMA, res.reasons)
        replaces = [
            ("ticketId", "ticket_id", "PLF-4501"), ("ticketId", "ticket", "PLF-4501"),
            ("successCriteria", "acceptanceCriteria", ["ok"]),
            ("scope", "allowedPaths", ["src/a.py"]),
        ]
        for old_k, new_k, val in replaces:
            with self.subTest(case=new_k):
                doc = {k: v for k, v in self.valid_ticket.items() if k != old_k}
                doc[new_k] = val
                self.assertIn(UNKNOWN_FIELD, admit_ticket(doc).reasons)
        direct_cases = [
            ("scope_paths", ("scope", {"paths": ["src/a.py"]}), UNKNOWN_FIELD, DECISION_REJECTED),
            ("root_unknown", ("unexpected", True), UNKNOWN_FIELD, DECISION_REJECTED),
            ("goal_no_title", ("goal", {"intent": "x"}), MISSING_GOAL, DECISION_NEEDS_INPUT),
            ("bad_metadata", ("metadata", ["bad"]), INVALID_METADATA, DECISION_REJECTED),
            ("non_str_goal", ("goal", 123), INVALID_GOAL, DECISION_REJECTED),
            ("str_scope", ("scope", "src/a.py"), INVALID_SCOPE, DECISION_REJECTED),
            ("pad_tid", ("ticketId", " PLF-4501 "), INVALID_TICKET_ID, DECISION_REJECTED),
            ("pad_repo", ("repository", " a/b "), INVALID_REPOSITORY, DECISION_REJECTED),
        ]
        for name, (k, val), code, dec in direct_cases:
            with self.subTest(case=name):
                r = admit_ticket({**self.valid_ticket, k: val})
                self.assertEqual(r.decision, dec)
                self.assertIn(code, r.reasons)
        nested = [
            ("scope", "forbidenPaths", ["x"], UNKNOWN_FIELD),
            ("scope", "components", ["  "], INVALID_SCOPE),
            ("route", "extra", "x", UNKNOWN_FIELD),
            ("route", "kind", 42, INVALID_ROUTE_TYPE),
            ("goal", "extra", "x", UNKNOWN_FIELD),
        ]
        for sec, k, val, code in nested:
            with self.subTest(case=f"{sec}_{k}"):
                doc = copy.deepcopy(self.valid_ticket)
                doc[sec][k] = val
                self.assertIn(code, admit_ticket(doc).reasons)
        bad_crit = copy.deepcopy(self.valid_ticket)
        bad_crit["successCriteria"][1] = {"id": "AC-02", "description": "ok", "extra": 1}
        self.assertIn(UNKNOWN_FIELD, admit_ticket(bad_crit).reasons)

    def test_placeholder_criteria_and_non_placeholder_mentions(self) -> None:
        placeholders = (
            "TBD", "  tbd  ", "do ustalenia", "Do Ustalenia", "pending", "N/A", "none",
            "declares no bounded acceptance; owner input is required",
            # The two texts that Coding Agent wrote into real tickets.
            "Issue 'Fix the gate' declares no bounded acceptance; owner input is required "
            "before this envelope becomes plannable work.",
            "Issue 'Don't stop' declares no bounded acceptance in a/b.py, c.md and the other "
            "paths it names; owner input is required before this envelope becomes plannable work.",
        )
        for ph in placeholders:
            with self.subTest(placeholder=ph):
                res = admit_ticket({**self.valid_ticket, "successCriteria": [ph]})
                self.assertEqual((res.admitted, res.decision), (False, DECISION_NEEDS_INPUT))
                self.assertEqual(res.reasons, (MISSING_SUCCESS_CRITERIA,))
                self.assertFalse(res.draft_plan_allowed)
                as_object = {"successCriteria": [{"id": "AC-01", "description": ph}]}
                self.assertEqual(admit_ticket({**self.valid_ticket, **as_object}).reasons, res.reasons)
        mixed = ["AC-01: ok", {"id": "AC-02", "description": "TBD"}]
        self.assertIn(MISSING_SUCCESS_CRITERIA, admit_ticket(
            {**self.valid_ticket, "successCriteria": mixed}).reasons)
        mentions = [
            "AC-01: reject bare TBD values", {"id": "AC-02", "description": "TBD ok"},
            "A ticket whose issue declares no bounded acceptance; owner input is required "
            "is shown as waiting",
            "The report lists each issue that declares no bounded acceptance",
        ]
        res_ok = admit_ticket({**self.valid_ticket, "successCriteria": mentions})
        self.assertTrue(res_ok.admitted and res_ok.draft_plan_allowed)

    def test_missing_inputs_field_validation(self) -> None:
        item = {"field": "successCriteria", "code": MISSING_SUCCESS_CRITERIA, "owner": "o:r"}
        res = admit_ticket({**self.valid_ticket, "missingInputs": [item]})
        self.assertEqual((res.admitted, res.decision), (False, DECISION_NEEDS_INPUT))
        self.assertIn(MISSING_SUCCESS_CRITERIA, res.reasons)
        self.assertFalse(res.draft_plan_allowed)
        bad_entries = [
            ([{"field": "nope", "code": MISSING_SCOPE}], INVALID_MISSING_INPUTS),
            ([{"field": "scope", "code": "UNKNOWN_CODE"}], INVALID_MISSING_INPUTS),
            ([{"field": "scope", "code": MISSING_GOAL}], INVALID_MISSING_INPUTS),
            ([{"field": "scope", "code": MISSING_SCOPE, "extra": "x"}], UNKNOWN_FIELD),
            ([{"field": "scope", "code": MISSING_SCOPE, "owner": "  "}], INVALID_MISSING_INPUTS),
            ("not-a-list", INVALID_MISSING_INPUTS), (["not-a-dict"], INVALID_MISSING_INPUTS),
        ]
        for bad_entry, expected in bad_entries:
            with self.subTest(bad_entry=bad_entry):
                r = admit_ticket({**self.valid_ticket, "missingInputs": bad_entry})
                self.assertEqual(r.decision, DECISION_REJECTED)
                self.assertIn(expected, r.reasons)

    def test_draft_plan_allowed_and_consent_lifecycle(self) -> None:
        now = datetime(2026, 12, 30, 8, 0, 0, tzinfo=UTC)
        no_scope = {k: v for k, v in self.valid_ticket.items() if k != "scope"}
        for doc in (
            no_scope, {**no_scope, "scope": []}, {**no_scope, "scope": {"allowedPaths": []}},
        ):
            res = admit_ticket(doc, at=now)
            self.assertEqual((res.admitted, res.decision), (False, DECISION_NEEDS_INPUT))
            self.assertEqual(res.reasons, (MISSING_SCOPE,))
            self.assertTrue(res.draft_plan_allowed and res.to_dict()["draftPlanAllowed"])
        r_sc = admit_ticket({**no_scope, "successCriteria": []}, at=now)
        self.assertEqual(set(r_sc.reasons), {MISSING_SCOPE, MISSING_SUCCESS_CRITERIA})
        self.assertFalse(r_sc.draft_plan_allowed)
        r_co = admit_ticket({**no_scope, "consent": {"status": "missing"}}, at=now)
        self.assertEqual(set(r_co.reasons), {MISSING_SCOPE, MISSING_CONSENT})
        self.assertFalse(r_co.draft_plan_allowed)
        valid_c = {"status": "valid", "grantId": "g-1", "expiresAt": "2027-01-15T00:00:00Z"}
        ok = {**self.valid_ticket, "ticketId": "PLF-7777", "revision": 2, "consent": valid_c}
        res_adm = admit_ticket(ok, at=now)
        self.assertTrue(res_adm.admitted and res_adm.ticket_id == "PLF-7777")
        for consent, exp in (
            ({"status": "expired"}, EXPIRED_CONSENT),
            ({"status": "valid", "expiresAt": "2026-12-29T00:00:00Z"}, EXPIRED_CONSENT),
            ({"status": "revoked"}, REVOKED_CONSENT),
            ({"status": "valid", "expiresAt": "bad-ts"}, INVALID_CONSENT),
        ):
            r = admit_ticket({**ok, "consent": consent}, at=now)
            self.assertEqual(r.decision, DECISION_REJECTED)
            self.assertIn(exp, r.reasons)
            self.assertFalse(r.draft_plan_allowed)

    def test_commands_compare_consent_expiry_with_the_time(self) -> None:
        def run(expires: str, *args: str) -> tuple[int, str]:
            consent = {"status": "valid", "expiresAt": expires}
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "ticket.json"
                path.write_text(json.dumps({**self.valid_ticket, "consent": consent}), "utf-8")
                output = io.StringIO()
                with redirect_stdout(output):
                    code = autonomy_check_main([*args, str(path)])
            return code, output.getvalue()

        day = "2027-01-02T00:00:00Z"
        for expires, args, expected in (
            ("2020-01-01T00:00:00Z", ("intake",), 1), ("2999-01-01T00:00:00Z", ("intake",), 0),
            (day, ("intake", "--at=2027-01-01T00:00:00Z"), 0), (day, ("intake", f"--at={day}"), 1),
            (day, ("validate", "--at=2027-01-01T00:00:00Z"), 0), (day, ("validate", f"--at={day}"), 1),
        ):
            with self.subTest(expires=expires, args=args):
                code, output = run(expires, *args)
                self.assertEqual((code, EXPIRED_CONSENT in output), (expected, bool(expected)))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run(day, "intake", "--at=tomorrow")

    def test_schema_soundness_and_spec_reason_code_parity(self) -> None:
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            Draft202012Validator = None
        if Draft202012Validator is not None:
            sp = ROOT / "schemas" / "autonomous-ticket-intake.schema.json"
            v = Draft202012Validator(json.loads(sp.read_text(encoding="utf-8")))
            vc = {"status": "valid", "grantId": "g-42", "expiresAt": "2027-01-01T00:00:00Z"}
            compact = {
                "schema": COMPAT_SCHEMA, "ticketId": "PLF-4503", "repository": "semcod/planfile",
                "route": {"executor": "semcod-planfile", "operation": "ticket_execution"},
                "goal": "Validate", "scope": ["src/a.py"], "successCriteria": ["AC-01: ok"],
            }
            for doc in (self.valid_ticket, {**self.valid_ticket, "consent": vc}, compact):
                self.assertTrue(admit_ticket(doc).admitted)
                v.validate(doc)
            wm = {**self.valid_ticket, "missingInputs": [{"field": "goal", "code": MISSING_GOAL}]}
            v.validate(wm)
            self.assertEqual(admit_ticket(wm).decision, DECISION_NEEDS_INPUT)
        spec_text = (ROOT / "spec" / "AUTONOMY_STANDARD.md").read_text(encoding="utf-8")
        s = spec_text.index("### 8.1 ")
        section = spec_text[s : spec_text.index("## 9. ", s)]
        pfx = ("MISSING_", "INVALID_", "UNSUPPORTED_", "UNBOUNDED_", "ESCAPING_",
               "UNKNOWN_", "SYNTHETIC_", "EXPIRED_", "REVOKED_")
        codes = [
            getattr(intake_mod, n) for n in intake_mod.__all__
            if n.startswith(pfx) and n != "MISSING_INPUT_FIELD_CODES"
        ]
        self.assertTrue(codes)
        for code in codes:
            self.assertIn(f"`{code}`", section)


if __name__ == "__main__":
    unittest.main()
