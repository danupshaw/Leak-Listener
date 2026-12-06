import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/leak_listener"

class Layout(unittest.TestCase):
    def test_marketplace_files(self):
        metadata = json.loads((ROOT / "hacs.json").read_text())
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(metadata["name"], "Leak Listener")
        self.assertTrue(manifest["config_flow"])
        self.assertEqual(manifest["domain"], COMPONENT.name)
        for relative in ["config_flow.py", "delivery.py", "panel.py", "leak-listener.js",
                         "services.yaml", "translations/en.json"]:
            self.assertTrue((COMPONENT / relative).is_file(), relative)

    def test_settings_layout(self):
        js = (COMPONENT / "leak-listener.js").read_text()
        self.assertIn('["timing","recent"]', js)
        self.assertIn('target.className="settings-column"', js)
        self.assertIn('row timing-field', js)
        self.assertIn('row.append(this.el("span",label),input)', js)
        self.assertIn(".settings-column{display:flex;flex-direction:column", js)

    def test_no_household_services_bundled(self):
        for path in COMPONENT.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".js", ".json", ".yaml"}:
                text = path.read_text().lower()
                for private in ["dans_iphone_14", "hassapp_salontablet", "texttodan", "echo_group_main_floor"]:
                    self.assertNotIn(private, text, str(path))

if __name__ == "__main__":
    unittest.main()
