# SPDX-License-Identifier: Apache-2.0
"""Tests for profiles/dockuri.json read-only catalog manifest and live invocations."""

from __future__ import annotations

import importlib.util
import inspect
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

MANIFEST_PATH = ROOT / "profiles" / "dockuri.json"
SECRET_PATTERN = re.compile(
    r"(?:"
    + "gh" + r"p_|"
    + "github_" + r"pat_|"
    + "sk" + r"-[A-Za-z0-9_-]{12,}|"
    + "AK" + r"IA[0-9A-Z]{16}|"
    + "PRIV" + r"ATE KEY|"
    + r"bearer\s+[A-Za-z0-9._-]{16,})",
    re.IGNORECASE,
)


def _load_strict(path: Path) -> dict:
    def unique_object(pairs: list[tuple[str, object]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def _load_module_from_path(rel_path: str):
    path = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(f"autonomy_manifest_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class AutonomyDockuriManifestTests(unittest.TestCase):
    def test_manifest_is_closed_read_only_and_secret_free(self) -> None:
        raw_text = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertIsNone(SECRET_PATTERN.search(raw_text))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "wellmanifest-autonomy")
        self.assertEqual(manifest["repository"], "https://github.com/wellmanifest/autonomy")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 7)
        ids = [op["id"] for op in ops]
        uris = [op["uri"] for op in ops]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(uris), len(set(uris)))

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://wellmanifest-autonomy/"))
            self.assertTrue(op["uri"].endswith("/v1"))
            self.assertTrue(op["effects"])
            self.assertTrue(set(op["effects"]).issubset({"pure", "read"}))
            self.assertEqual(op["inputSchema"]["type"], "object")
            self.assertIs(op["inputSchema"]["additionalProperties"], False)

    def test_all_seven_runtime_refs_resolve_match_signatures_and_invoke(self) -> None:
        manifest = _load_strict(MANIFEST_PATH)
        resolved: dict[str, object] = {}
        for op in manifest["operations"]:
            rel_path, symbol = op["runtimeRef"].split(":", 1)
            self.assertTrue(rel_path.startswith("src/"), rel_path)
            module = _load_module_from_path(rel_path)
            target = getattr(module, symbol, None)
            self.assertTrue(callable(target), f"{op['runtimeRef']} is not callable")
            params = set(inspect.signature(target).parameters)
            declared = set(op["inputSchema"]["properties"])
            required = set(op["inputSchema"]["required"])
            self.assertTrue(required.issubset(params))
            self.assertTrue(declared.issubset(params))
            resolved[op["id"]] = target

        valid_path = ROOT / "examples" / "valid" / "project.autonomy.json"
        valid_doc = _load_strict(valid_path)
        self.assertEqual(resolved["validate_autonomy_document"](valid_doc), [])
        self.assertEqual(resolved["load_and_validate_autonomy"](valid_path), [])

        req = {
            "kind": "human-assistance-request",
            "requestId": "human-assist/smoke-1",
            "requestDigest": "sha256:" + "a" * 64,
            "profile": "wellmanifest.autonomy/human-assistance/v1",
            "subject": {
                "repository": "example/example-api",
                "ticket": "ticket-123",
                "headSha": "1" * 40,
                "baseSha": "2" * 40,
                "profile": "wellmanifest.autonomy/supervisor-continuation/v1",
            },
            "riskTier": "high",
            "reason": "production access is outside the standing grant",
            "question": "Approve the bounded production operation?",
            "requestedDecision": "approve",
            "issuedAt": "2026-09-15T08:00:00Z",
            "expiresAt": "2026-09-15T09:00:00Z",
            "status": "pending",
            "effectsFrozen": True,
        }
        self.assertEqual(resolved["check_autonomy_human_request"](req), [])
        resp_errors = resolved["check_autonomy_human_response"]({}, req)
        self.assertIsInstance(resp_errors, list)
        self.assertTrue(resp_errors)

        decision_errors = resolved["check_autonomy_decision"](
            {
                "action": "dispatch_validation",
                "validatorAvailable": True,
                "authorityVerified": False,
            }
        )
        self.assertIn("SC-001", decision_errors)

        adoption = {
            "applicable": True,
            "profile": "wellmanifest.autonomy/supervisor-continuation/v1",
            "revision": "a" * 40,
            "digest": "sha256:" + "b" * 64,
            "publishedRevisionVerified": True,
            "conformancePassed": True,
            "validationReceiptRef": "receipt://validation/1",
            "effectCapable": True,
            "runtimeReadbackVerified": True,
            "runtimeReceiptRef": "receipt://runtime/1",
        }
        self.assertEqual(resolved["check_autonomy_adoption"](adoption), [])

        fleet = resolved["check_autonomy_fleet"](["example/repo-a"], [])
        self.assertIsInstance(fleet, dict)
        self.assertIs(fleet["ok"], False)


if __name__ == "__main__":
    unittest.main()
