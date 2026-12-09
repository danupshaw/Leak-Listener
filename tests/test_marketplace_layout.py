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

    def test_appearance_and_mobile_layout(self):
        js = (COMPONENT / "leak-listener.js").read_text()
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertIn('const LL_VERSION="' + manifest["version"] + '"', js)
        for marker in ('density:"compact"', 'data-theme=aqua', 'data-theme=slate',
                       'view==="testing"', 'battery-entry', 'battery-dialog',
                       'aria-pressed', 'nav.primary-nav', 'env(safe-area-inset-top',
                       '["selection","photos"]', '["settings","history"]'):
            self.assertIn(marker, js)
        self.assertIn('leak_listener_static_122', (COMPONENT / "panel.py").read_text())
        self.assertIn('leak_listener_static_122', js)

    def test_collapsible_alerts_and_surface_hierarchy(self):
        import re
        js = (COMPONENT / "leak-listener.js").read_text()
        self.assertIn('const collapsible=page==="settings"||page==="automations"', js)
        self.assertIn('section:collapsible', js)
        self.assertIn('if(collapsible)', js)
        self.assertIn('"alerts:"+view:view', js)
        self.assertIn('this._alertStatus.textContent=count?', js)
        self.assertIn('background:var(--ll-section-surface', js)
        self.assertIn('background:var(--ll-item-surface', js)
        for theme in ("aqua", "slate"):
            css = re.search(r':host\(\[data-theme=' + theme + r'\]\)\{([^}]+)\}', js).group(1)
            values = dict(re.findall(r'(--[\w-]+):([^;]+)', css))
            self.assertEqual(len({values[key] for key in ("--primary-background-color", "--ll-section-surface", "--ll-item-surface")}), 3)

    def test_user_facing_dashboard_copy(self):
        js = (COMPONENT / "leak-listener.js").read_text()
        self.assertNotIn("github", js.lower())
        self.assertIn("Photos are stored locally in Home Assistant.", js)
        self.assertIn("Alarm timing is in Alerts or Settings.", js)

    def test_protected_icon_blobs(self):
        import hashlib
        expected = {"assets/icon.png": "74d9a0b771ffe9e5d625f915058d6de950e59b67",
                    "custom_components/leak_listener/brand/icon.png": "74d9a0b771ffe9e5d625f915058d6de950e59b67",
                    "assets/icon-outline.png": "8208b1728017d6f58755c8e4a059914e84711d5f",
                    "assets/icon-retro.png": "6c749dbcc0bbed1cfadc6b89e2f96cd548aedd8e"}
        for path, digest in expected.items():
            data = (ROOT / path).read_bytes()
            blob = b"blob " + str(len(data)).encode() + bytes([0]) + data
            self.assertEqual(hashlib.sha1(blob).hexdigest(), digest, path)

    def test_no_household_services_bundled(self):
        for path in COMPONENT.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".js", ".json", ".yaml"}:
                text = path.read_text().lower()
                for private in ["dans_iphone_14", "hassapp_salontablet", "texttodan", "echo_group_main_floor"]:
                    self.assertNotIn(private, text, str(path))

if __name__ == "__main__":
    unittest.main()
