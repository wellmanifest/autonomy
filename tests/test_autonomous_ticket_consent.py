"""Consent rules of autonomous ticket admission: silence is never consent."""

from __future__ import annotations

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

from autonomous_ticket_intake import (  # noqa: E402
    CANONICAL_SCHEMA,
    DECISION_NEEDS_INPUT,
    DECISION_REJECTED,
    EXPIRED_CONSENT,
    INVALID_CONSENT,
    MISSING_CONSENT,
    MISSING_SCOPE,
    MISSING_SUCCESS_CRITERIA,
    REVOKED_CONSENT,
    admit_ticket,
)
from autonomy_check import main as autonomy_check_main  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


class AutonomousTicketConsentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.valid_ticket: dict = {
            "schema": CANONICAL_SCHEMA,
            "ticketId": "PLF-4501",
            "repository": "wellmanifest/autonomy",
            "route": {"executor": "subactor-coding-agent", "operation": "code_implementation"},
            "goal": "Hold tickets without consent",
            "scope": ["src/a.py"],
            "successCriteria": ["AC-01: ok"],
            "consent": {"status": "valid", "grantId": "g-1"},
        }

    def test_silence_is_not_consent(self) -> None:
        self.assertTrue(admit_ticket(self.valid_ticket).admitted)
        silent = {k: v for k, v in self.valid_ticket.items() if k != "consent"}
        # What a producer writes for a labelled issue: the label is not consent.
        labelled = {**silent, "metadata": {"labels": ["subactor:autonomy"], "consent": "valid"}}
        for doc in (
            silent, labelled, {**silent, "consent": None},
            {**silent, "consent": {"status": "missing"}},
            {**silent, "consent": {"status": "valid"}},
        ):
            with self.subTest(consent=doc.get("consent", "absent")):
                res = admit_ticket(doc)
                self.assertEqual((res.admitted, res.decision), (False, DECISION_NEEDS_INPUT))
                self.assertEqual(res.reasons, (MISSING_CONSENT,))
                self.assertEqual(res.missing_fields, ("consent",))
                self.assertTrue(res.draft_plan_allowed)

    def test_added_scope_does_not_replace_consent(self) -> None:
        held = {**self.valid_ticket, "scope": []}
        del held["consent"]
        first = admit_ticket(held)
        self.assertEqual(set(first.reasons), {MISSING_SCOPE, MISSING_CONSENT})
        self.assertTrue(first.draft_plan_allowed)
        self.assertEqual(admit_ticket({**held, "scope": ["src/a.py"]}).reasons, (MISSING_CONSENT,))
        no_criteria = admit_ticket({**held, "successCriteria": []})
        self.assertFalse(no_criteria.draft_plan_allowed)

    def test_expired_status_wins_over_a_missing_grant(self) -> None:
        consent = {"status": "valid", "expiresAt": "2020-01-01T00:00:00Z"}
        res = admit_ticket(
            {**self.valid_ticket, "consent": consent}, at=datetime(2026, 12, 30, tzinfo=UTC)
        )
        self.assertEqual(res.decision, DECISION_REJECTED)
        self.assertFalse(res.draft_plan_allowed)

    def test_schema_requires_consent_and_a_named_grant(self) -> None:
        path = ROOT / "schemas" / "autonomous-ticket-intake.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("consent", schema["required"])
        self.assertEqual(schema["properties"]["consent"]["then"], {"required": ["grantId"]})
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return
        validator = Draft202012Validator(schema)
        validator.validate(self.valid_ticket)
        validator.validate({**self.valid_ticket, "consent": {"status": "missing"}})
        silent = {k: v for k, v in self.valid_ticket.items() if k != "consent"}
        for doc in (silent, {**silent, "consent": {"status": "valid"}}):
            self.assertFalse(validator.is_valid(doc))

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
        self.assertTrue(r_co.draft_plan_allowed)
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
            consent = {"status": "valid", "grantId": "g-1", "expiresAt": expires}
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "ticket.json"
                path.write_text(json.dumps({**self.valid_ticket, "consent": consent}), "utf-8")
                with redirect_stdout(io.StringIO()) as output:
                    return autonomy_check_main([*args, str(path)]), output.getvalue()

        day, earlier = "2027-01-02T00:00:00Z", "--at=2027-01-01T00:00:00Z"
        for expires, args, expected in (
            ("2020-01-01T00:00:00Z", ("intake",), 1), ("2999-01-01T00:00:00Z", ("intake",), 0),
            (day, ("intake", earlier), 0), (day, ("intake", f"--at={day}"), 1),
            (day, ("validate", earlier), 0), (day, ("validate", f"--at={day}"), 1),
        ):
            with self.subTest(expires=expires, args=args):
                code, output = run(expires, *args)
                self.assertEqual((code, EXPIRED_CONSENT in output), (expected, bool(expected)))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run(day, "intake", "--at=tomorrow")


if __name__ == "__main__":
    unittest.main()
