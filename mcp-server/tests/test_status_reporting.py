"""Status reporting: route listings say whether "online" is a live probe or the router's cached flag, and the
ping catalog entry names the stable classifications (a target stopped in Config is not "rebooting")."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from twincat_mcp.catalog import Catalog

ROOT = Path(__file__).resolve().parents[2]


class PingStatusTests(unittest.TestCase):
    def test_catalog_names_the_stable_classifications(self):
        description = Catalog().get("runtime.ping_target")["description"]
        for name in (
            "config",
            "stopped",
            "runtimeUnavailable",
            "rebooting (only while a state is changing)",
        ):
            self.assertIn(name, description)

    def test_native_classifier_reports_changing_states_only_as_rebooting(self):
        path = ROOT / "TcAutomation" / "Commands" / "PingTargetCommand.cs"
        source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        stable = (
            'private static readonly string[] StableStates = { "Run", "Config", "Stop", "Error" };'
        )
        self.assertIn(stable, source)
        self.assertIn('if (changing)\n                return "rebooting";', source)
        self.assertIn('return "config";', source)
        self.assertIn("result.SystemServiceState = sysProbe.AdsState;", source)


if __name__ == "__main__":
    unittest.main()
