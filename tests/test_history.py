from pathlib import Path
import importlib.util
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "custom_components/leak_listener/history.py"
spec = importlib.util.spec_from_file_location("ll_history", SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ArchiveTests(unittest.TestCase):
    def test_persistence_and_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.sqlite3"
            history = module.History(path)
            history.initialize()
            rows = [{"timestamp": i, "kind": "leak" if i%2 else "dry", "entity_id": "binary_sensor.a",
                     "name": "A", "area": "Home", "detail": str(i)} for i in range(250,0,-1)]
            history.append(rows)
            history.append(rows)
            first = history.page(100)
            self.assertEqual(first["total"], 250)
            self.assertEqual(first["rows"][0]["timestamp"], 250)
            history.append([{**rows[0],"timestamp":251}])
            second = history.page(100, first["next_before"], first["snapshot"])
            third = history.page(100, second["next_before"], first["snapshot"])
            self.assertEqual(len(first["rows"]+second["rows"]+third["rows"]), 250)
            self.assertIsNone(third["next_before"])
            self.assertEqual(module.History(path).page(10)["total"], 251)
            self.assertEqual(history.page(1000, kind="dry")["total"],126)

if __name__ == "__main__":
    unittest.main()
