"""Isolated discovery/attachment checks; no real devices or HA instance."""
import ast
import asyncio
import json
import unittest
from pathlib import Path
from types import SimpleNamespace

SOURCE = Path(__file__).resolve().parents[1] / "custom_components/leak_listener/buttons.py"
tree = ast.parse(SOURCE.read_text())
tree.body = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in {"press_trigger", "trigger_key", "attach"}]
namespace = {"json": json}
exec(compile(tree, str(SOURCE), "exec"), namespace)

class NativeButtonTests(unittest.IsolatedAsyncioTestCase):
    def test_accept_only_supported_press_types(self):
        for domain, kind, subtype in [("mqtt","action","single"),("zha","remote_button_short_press","button_1"),("zwave_js","scene_activation","1")]:
            self.assertTrue(namespace["press_trigger"]({"domain":domain,"type":kind,"subtype":subtype}))
        for domain, kind, subtype in [("mqtt","turned_on","button"),("binary_sensor","opened","door"),("mqtt","action",None),("mqtt","action","")]:
            self.assertFalse(namespace["press_trigger"]({"domain":domain,"type":kind,"subtype":subtype}))

    async def test_attach_exact_trigger_and_validate(self):
        calls=[]
        async def validate(hass, config):
            calls.append(("validate", config))
            return config
        async def attach(hass, config, action, info):
            calls.append(("attach", config, info))
            return lambda: None
        namespace["device_trigger"]=SimpleNamespace(async_validate_trigger_config=validate,async_attach_trigger=attach)
        key=namespace["trigger_key"]({"domain":"mqtt","type":"action","subtype":"single","device_id":"ignored"})
        unsub=await namespace["attach"](object(),"device:example",key,lambda _:None)
        self.assertTrue(callable(unsub))
        self.assertEqual(calls[0][1],{"platform":"device","device_id":"example","domain":"mqtt","type":"action","subtype":"single"})
        self.assertEqual(calls[1][1],calls[0][1])
        with self.assertRaises(ValueError):
            await namespace["attach"](object(),"device:example",json.dumps({"domain":"mqtt","type":"turned_on","subtype":"single"}),lambda _:None)

if __name__ == "__main__":
    unittest.main()
