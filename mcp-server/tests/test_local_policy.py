import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from twincat_mcp.catalog import Catalog
from twincat_mcp.engine import Engine
from twincat_mcp.errors import OperationError
from twincat_mcp.local_policy import ALLOWED_ENV, ROUTE_OPERATIONS, check_targets

LOCAL = "10.0.2.15.1.1"


class LocalPolicyTests(unittest.TestCase):
    def test_route_operations_are_unavailable(self):
        catalog = Catalog()
        for name in ROUTE_OPERATIONS:
            self.assertIs(catalog.get(name)["available"], False)
        self.assertFalse(
            [m for m in catalog.search("route")["matches"] if m["operation"] in ROUTE_OPERATIONS]
        )

    def test_route_operations_are_refused_before_dispatch(self):
        with patch.dict(os.environ, {ALLOWED_ENV: LOCAL}):
            with self.assertRaises(OperationError) as error:
                check_targets("system.routes", {})
        self.assertEqual("unsupported_integration", error.exception.code)

    def test_unset_allowlist_refuses_every_target(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(OperationError) as error:
                check_targets("runtime.get_state", {"amsNetId": LOCAL})
        self.assertEqual("target_not_allowed", error.exception.code)

    def test_only_listed_target_passes(self):
        with patch.dict(os.environ, {ALLOWED_ENV: LOCAL}):
            check_targets("runtime.get_state", {"amsNetId": LOCAL})
            check_targets("system.status", {})
            with self.assertRaises(OperationError):
                check_targets("runtime.get_state", {"amsNetId": "192.168.1.10.1.1"})

    def test_sequence_steps_are_checked(self):
        steps = [
            {"operation": "runtime.get_state", "arguments": {"amsNetId": LOCAL}},
            {"operation": "runtime.get_state", "arguments": {"amsNetId": "5.6.7.8.1.1"}},
        ]
        with patch.dict(os.environ, {ALLOWED_ENV: LOCAL}):
            with self.assertRaises(OperationError):
                check_targets("workflow.sequence", {"steps": steps})

    def test_engine_refuses_foreign_context_before_queueing(self):
        engine = Engine(state_dir=os.environ.get("TEMP", "."), backend=object())
        with patch.dict(os.environ, {ALLOWED_ENV: LOCAL}):
            with self.assertRaises(OperationError) as error:
                engine.execute(
                    "context.open",
                    {"solutionPath": "C:/x.sln", "amsNetId": "5.6.7.8.1.1", "plcName": "PLC"},
                    "key-1",
                )
        self.assertEqual("target_not_allowed", error.exception.code)


if __name__ == "__main__":
    unittest.main()
