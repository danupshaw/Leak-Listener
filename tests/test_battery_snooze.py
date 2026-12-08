import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("battery", Path(__file__).resolve().parents[1] / "custom_components/leak_listener/battery.py")
battery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(battery)

class Battery(unittest.TestCase):
    cfg = {"battery_threshold": 20, "critical_battery_threshold": 5}
    def row(self, value, flag=False):
        return {"batteries": [{"value": value}], "low_flag": flag}
    def test_duration(self):
        row = self.row(17)
        snooze = battery.make_snooze(row, self.cfg, 100, minutes=60)
        state, kept, reason = battery.evaluate(row, self.cfg, None, snooze, 3699)
        self.assertEqual(kept, snooze)
        self.assertIsNone(reason)
        self.assertEqual(battery.evaluate(row, self.cfg, state, kept, 3700)[2], "low")
    def test_level_and_skipped_threshold(self):
        snooze = battery.make_snooze(self.row(17), self.cfg, 100, level=10)
        for level in (10, 8):
            self.assertEqual(battery.evaluate(self.row(level), self.cfg, None, snooze, 110)[2], "low")
    def test_either(self):
        s = battery.make_snooze(self.row(17), self.cfg, 100, minutes=1, level=10)
        self.assertEqual(battery.evaluate(self.row(10), self.cfg, None, s, 101)[2], "low")
        self.assertEqual(battery.evaluate(self.row(15), self.cfg, None, s, 160)[2], "low")
    def test_critical_override(self):
        s = battery.make_snooze(self.row(17), self.cfg, 100, minutes=1000)
        state, s, reason = battery.evaluate(self.row(5), self.cfg, {"last_alert": 90, "critical": False}, s, 110)
        self.assertIsNone(s)
        self.assertEqual(reason, "critical")
        self.assertIsNone(battery.evaluate(self.row(4), self.cfg, state, None, 111)[2])
        with self.assertRaises(ValueError):
            battery.make_snooze(self.row(5), self.cfg, 100, minutes=60)
    def test_disabled_override(self):
        cfg = {**self.cfg, "critical_battery_threshold": 0}
        s = battery.make_snooze(self.row(17), cfg, 100, minutes=60)
        self.assertIsNone(battery.evaluate(self.row(2), cfg, None, s, 110)[2])
    def test_unknown_and_recovery(self):
        s = battery.make_snooze(self.row(17), self.cfg, 100, level=10)
        prior = {"last_alert": 90, "critical": False}
        self.assertEqual(battery.evaluate(self.row(None), self.cfg, prior, s, 110), (prior,s,None))
        self.assertEqual(battery.evaluate(self.row(100), self.cfg, prior, s, 110), (None,None,"recovered"))
    def test_independence_and_validation(self):
        s = battery.make_snooze(self.row(17), self.cfg, 100, level=10)
        self.assertIsNone(battery.evaluate(self.row(17), self.cfg, None, s, 110)[2])
        self.assertEqual(battery.evaluate(self.row(17), self.cfg, None, None, 110)[2], "low")
        with self.assertRaises(ValueError):
            battery.make_snooze(self.row(17), self.cfg, 100, level=17)

    def test_time_expires_during_unknown(self):
        s = battery.make_snooze(self.row(17), self.cfg, 100, minutes=1)
        prior = {"last_alert": 90, "critical": False}
        state, snooze, reason = battery.evaluate(self.row(None), self.cfg, prior, s, 160)
        self.assertIsNone(snooze)
        self.assertIsNone(reason)
        self.assertEqual(battery.evaluate(self.row(17), self.cfg, state, snooze, 170)[2], "low")
    def test_critical_reentry(self):
        state, _, reason = battery.evaluate(self.row(5), self.cfg, None, None, 100)
        self.assertEqual(reason, "critical")
        state, _, reason = battery.evaluate(self.row(7), self.cfg, state, None, 110)
        self.assertIsNone(reason)
        self.assertEqual(battery.evaluate(self.row(5), self.cfg, state, None, 120)[2], "critical")
