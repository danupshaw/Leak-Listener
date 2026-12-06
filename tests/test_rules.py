"""Isolated rule and photo validation tests; HA integration acceptance remains separate."""
import ast
import base64
from copy import deepcopy
from pathlib import Path
import unittest
import time

ROOT = Path(__file__).resolve().parents[1] / "custom_components/leak_listener"

def isolated(path, names, extra):
    tree = ast.parse((ROOT / path).read_text())
    tree.body = [n for n in tree.body if
                 isinstance(n, ast.FunctionDef) and n.name in names or
                 isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) and t.id in names for t in n.targets)]
    ns = dict(extra)
    exec(compile(tree, path, "exec"), ns)
    return ns

r = isolated("rules.py", {"CHANNELS", "DEFAULT_RULES", "default_rule", "apply_rule_change"}, {"deepcopy": deepcopy, "time": time})
import binascii
p = isolated("photos.py", {"MAX_BYTES", "validate_jpeg"}, {"base64": base64, "binascii": binascii})

class Rules(unittest.TestCase):
    def setUp(self):
        self.rules = {k:r["default_rule"](k) for k in r["DEFAULT_RULES"]}

    def change(self, action, **kwargs):
        r["apply_rule_change"](self.rules, "leak", action, **kwargs)

    def test_pause_resume_independent(self):
        self.change("pause")
        self.assertEqual(self.rules["leak"]["status"], "paused")
        self.assertEqual(self.rules["reminder"]["status"], "active")
        self.change("resume")
        self.assertEqual(self.rules["leak"]["status"], "active")

    def test_customize_delete_reinstall(self):
        self.change("customize", channels=["tablet"], prefix="Check now")
        self.assertEqual(self.rules["leak"]["channels"], ["tablet"])
        self.assertEqual(self.rules["leak"]["prefix"], "Check now")
        self.change("delete")
        self.assertEqual(self.rules["leak"]["status"], "deleted")
        self.assertEqual(self.rules["leak"]["channels"], [])
        with self.assertRaises(ValueError):
            self.change("resume")
        self.change("reinstall")
        self.assertEqual(self.rules["leak"], r["default_rule"]("leak"))

    def test_timed_snooze_and_resume(self):
        self.change("snooze", minutes=15)
        self.assertGreater(self.rules["leak"]["snooze_until"], time.time()+890)
        self.assertEqual(self.rules["leak"]["status"], "active")
        self.assertEqual(self.rules["reminder"]["snooze_until"], 0)
        self.change("resume")
        self.assertEqual(self.rules["leak"]["snooze_until"], 0)
        with self.assertRaises(ValueError):
            self.change("snooze", minutes=0)

    def test_invalid_channels_and_prefix(self):
        with self.assertRaises(ValueError):
            self.change("customize", channels=["invalid"])
        with self.assertRaises(ValueError):
            self.change("customize", prefix="a"*121)

    def test_photo_limits_and_format(self):
        valid = base64.b64encode(b"\xff\xd8\xffabc\xff\xd9").decode()
        self.assertEqual(p["validate_jpeg"](valid), valid)
        for bad in [None, "!!", base64.b64encode(b"PNG").decode(), "A"*900000]:
            with self.assertRaises(ValueError):
                p["validate_jpeg"](bad)

if __name__ == "__main__":
    unittest.main()
