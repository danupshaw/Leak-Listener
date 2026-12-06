"""Isolated delivery and button safety tests. No HA or actual devices are invoked."""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace
import time
import unittest

ROOT = Path(__file__).resolve().parents[1] / "custom_components/leak_listener"

def extract(path, class_name, methods, namespace):
    tree = ast.parse((ROOT / path).read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
    cls.body = [n for n in cls.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in methods]
    exec(compile(ast.Module(body=[cls], type_ignores=[]), path, "exec"), namespace)
    return namespace[class_name]

Monitor = extract("__init__.py", "Monitor", {"apply_button"}, {"time": time})
Delivery = extract("delivery.py", "Delivery", {"deliver","test_rule"}, {"time":time, "asyncio":asyncio, "PATH":"/leak-listener","STATUS":"sensor.leak_listener_status"})

class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_button_targets_only_snapshot(self):
        m = Monitor()
        m.lock = asyncio.Lock()
        m.data = {"incidents": {
            "a": {"id":"one","name":"A","area":"Home","acknowledged":False},
            "b": {"id":"new","name":"B","area":"Home","acknowledged":False},
            "c": {"id":"three","name":"C","area":"Home","acknowledged":True}}}
        m.rows = {}
        m.log = lambda *args: None
        m.publish = lambda: None
        async def save(): pass
        m.save = save
        await m.apply_button("snooze", 15, {"a":"one","b":"old","c":"three"})
        self.assertGreater(m.data["incidents"]["a"]["snooze_until"],time.time()+890)
        self.assertNotIn("snooze_until",m.data["incidents"]["b"])
        self.assertNotIn("snooze_until",m.data["incidents"]["c"])
        await m.apply_button("acknowledge", 15, {"a":"one","b":"old"})
        self.assertTrue(m.data["incidents"]["a"]["acknowledged"])
        self.assertTrue(m.data["incidents"]["a"]["lights_muted"])
        self.assertFalse(m.data["incidents"]["b"]["acknowledged"])

    async def test_manual_delivery_does_not_create_incident(self):
        d=Delivery()
        d.entry=SimpleNamespace(data={"phone":["phone_demo"],"voice":["speaker_demo"],"lights":["light.demo"],"flash_enabled":True},options={})
        d.rules=SimpleNamespace(rules={"leak":{"status":"paused","channels":["phone","voice","lights"],"prefix":"","label":"New leak","description":"A sensor reports water."}})
        d.hass=SimpleNamespace(states=SimpleNamespace(get=lambda x:None))
        calls=[]
        async def call(domain,service,data):
            calls.append((domain,service,data))
            return service!="speaker_demo"
        d.call=call
        result=await d.test_rule("leak")
        self.assertEqual(len(result),3)
        self.assertEqual(sum(r["accepted"] for r in result),2)
        self.assertTrue(all("TEST" in data.get("message","") for _,_,data in calls))
        self.assertFalse(any(domain=="light" for domain,_,_ in calls))
        self.assertFalse(any(data.get("data",{}).get("push") for _,_,data in calls))
        await d.test_rule("leak",True)
        self.assertTrue(any(domain=="light" for domain,_,_ in calls))
        d.rules.rules["leak"]["status"]="deleted"
        with self.assertRaises(ValueError):
            await d.test_rule("leak")

if __name__=="__main__":
    unittest.main()
