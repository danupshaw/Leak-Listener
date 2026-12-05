"""Exercise the actual incident methods without installing Home Assistant.

This intentionally isolates the pure incident state machine using its AST.
It does not test the HA adapter, registry discovery, storage or notifications.
"""
import ast
from pathlib import Path
import unittest
import uuid

SOURCE = Path(__file__).resolve().parents[1] / "custom_components/leak_listener/__init__.py"
tree = ast.parse(SOURCE.read_text())
monitor = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Monitor")
monitor.body = [n for n in monitor.body if isinstance(n, ast.FunctionDef) and n.name in {"process_incident", "event", "log"}]
namespace = {"uuid": uuid}
exec(compile(ast.fix_missing_locations(ast.Module(body=[monitor], type_ignores=[])), str(SOURCE), "exec"), namespace)
Monitor = namespace["Monitor"]

class Incidents(unittest.TestCase):
    def setUp(self):
        self.m = Monitor()
        self.m.data = {"incidents": {}, "pending": {}, "tests": {}, "history": []}
        self.m.config = {"reminder_minutes": 5}
        self.m.startup_recheck = set()
        self.row = {"entity_id": "binary_sensor.a", "name": "Sensor A", "area": "Kitchen"}
        self.events = []

    def change(self, state, now, row=None, restarting=False):
        row = row or self.row
        return self.m.process_incident(row["entity_id"], row, state, now, self.events, restarting)

    def test_new_and_repeat_and_dry(self):
        self.change("on", 1000)
        self.change("on", 1299)
        self.change("on", 1300)
        self.change("off", 1330)
        self.assertEqual([e["kind"] for e in self.events], ["leak", "reminder", "dry"])
        self.assertFalse(self.m.data["incidents"])

    def test_acknowledgment_does_not_clear_leak(self):
        self.change("on", 1000)
        inc = self.m.data["incidents"][self.row["entity_id"]]
        inc["acknowledged"] = True
        self.change("on", 2000)
        self.assertEqual(len(self.events), 1)
        self.assertIn(self.row["entity_id"], self.m.data["incidents"])
        self.change("off", 2010)
        self.change("on", 2020)
        self.assertNotEqual(self.m.data["incidents"][self.row["entity_id"]]["id"], inc["id"])
        self.assertEqual([e["kind"] for e in self.events], ["leak", "dry", "leak"])

    def test_independent_incidents_and_light_mute(self):
        b = {"entity_id":"binary_sensor.b","name":"Sensor B","area":"Attic"}
        self.change("on", 1000)
        self.m.data["incidents"][self.row["entity_id"]]["lights_muted"] = True
        self.change("on", 1001, b)
        self.change("on", 1301)
        self.change("on", 1301, b)
        self.assertFalse(self.events[2]["flash_allowed"])
        self.assertTrue(self.events[3]["flash_allowed"])
        self.assertEqual(len(self.m.data["incidents"]), 2)

    def test_unavailable_is_not_dry(self):
        self.change("on", 1000)
        self.change("unavailable", 1300)
        self.assertIn(self.row["entity_id"], self.m.data["incidents"])
        self.assertEqual(self.events[-1]["kind"], "reminder")
        self.assertIn("NOT been confirmed", self.events[-1]["message"])

    def test_startup_rechecks_wet_after_unavailable(self):
        self.change("on", 1000)
        self.m.startup_recheck.add(self.row["entity_id"])
        self.change("unavailable", 1005, restarting=True)
        self.change("on", 1006)
        self.assertEqual(self.events[-1]["kind"], "restart")
        self.change("on", 1007)
        self.assertEqual(len(self.events), 2)

    def test_snooze_only_delays_reminder(self):
        self.change("on", 1000)
        self.m.data["incidents"][self.row["entity_id"]]["snooze_until"] = 1400
        self.change("on", 1300)
        self.assertEqual(len(self.events), 1)
        self.change("on", 1400)
        self.assertEqual(self.events[-1]["kind"], "reminder")

    def test_physical_test_requires_wet_and_dry(self):
        eid = self.row["entity_id"]
        self.m.data["pending"][eid] = {"expires": 1900, "wet": False}
        self.change("off", 1000)
        self.assertNotIn(eid, self.m.data["tests"])
        self.change("on", 1005)
        self.assertTrue(self.events[-1]["test"])
        self.assertFalse(self.events[-1]["flash_allowed"])
        self.change("off", 1010)
        self.assertEqual(self.m.data["tests"][eid], 1010)
        self.assertNotIn(eid, self.m.data["pending"])

    def test_expired_wet_test_becomes_real_alert(self):
        eid = self.row["entity_id"]
        self.m.data["pending"][eid] = {"expires": 1005, "wet": False}
        self.change("on", 1000)
        self.m.data["incidents"][eid]["acknowledged"] = True
        self.change("on", 1006)
        self.assertFalse(self.events[-1]["test"])
        self.assertFalse(self.m.data["incidents"][eid]["acknowledged"])
        self.assertNotIn(eid, self.m.data["tests"])

    def test_brief_wet_dry_is_detected(self):
        self.change("on", 1000)
        self.change("off", 1000.1)
        self.assertEqual([e["kind"] for e in self.events], ["leak", "dry"])

if __name__ == "__main__":
    unittest.main()
