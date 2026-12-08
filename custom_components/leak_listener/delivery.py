"""Notification routing for GUI-installed Leak Listener."""
from __future__ import annotations
import asyncio
import logging
import time
from datetime import timedelta
from homeassistant.helpers.event import async_track_time_interval
from .rules import RuleBook
from .config_flow import service_labels, friendly_service

_LOGGER = logging.getLogger(__name__)
PATH = "/leak-listener"
EVENT = "leak_listener_alert"
STATUS = "sensor.leak_listener_status"

class Delivery:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.unsubs = []
        self.tasks = set()
        self.watchdog_warned = False
        self.rules = RuleBook(hass)

    def targets(self):
        cfg = {**self.entry.data, **self.entry.options}
        labels = service_labels(self.hass)
        return {key: [friendly_service(s, labels) for s in cfg.get(key, [])] for key in ("phone", "tablet", "text", "voice")} | {
            "lights": [self.hass.states.get(e).name if self.hass.states.get(e) else e for e in cfg.get("lights", [])] if cfg.get("flash_enabled") else []
        }

    def start(self):
        self.unsubs.append(self.hass.bus.async_listen(EVENT, self.receive))
        self.unsubs.append(async_track_time_interval(self.hass, self.watchdog, timedelta(minutes=5)))

    async def stop(self):
        for unsub in self.unsubs:
            unsub()
        for task in list(self.tasks):
            task.cancel()
        if self.tasks:
            await asyncio.gather(*list(self.tasks), return_exceptions=True)

    async def receive(self, event):
        task = asyncio.current_task()
        if task:
            self.tasks.add(task)
        try:
            await self.deliver(event.data)
        finally:
            if task:
                self.tasks.discard(task)

    async def call(self, domain, service, data):
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
        except Exception:
            _LOGGER.exception("Leak Listener delivery failed: %s.%s", domain, service)
            return False
        return True

    async def deliver(self, n):
        cfg = {**self.entry.data, **self.entry.options}
        incident = n.get("incident_id") or ""
        kind = n.get("kind", "health")
        rule = self.rules.rules.get(n.get("rule_id", kind))
        manual_test = n.get("manual_test") is True
        enabled = bool(rule and rule["status"] != "deleted" and (manual_test or (rule["status"] == "active" and time.time() >= rule.get("snooze_until", 0))))
        channels = set(rule["channels"]) if enabled else set()
        name = str(n.get("notification_key") or n.get("entity_id", "monitoring_engine")).replace(".", "_")
        tag = "leak-listener-" + (incident or name)
        pid = "leak_listener_" + (incident or name)
        title, message = n["title"], n["message"]
        if enabled and rule["prefix"]:
            message = rule["prefix"] + " — " + message
        actions = [{"action": "URI", "title": "Open Leak Listener", "uri": PATH}]
        if n.get("critical") and incident:
            # Android shows at most three actions. The notification body still opens the panel.
            status = self.hass.states.get(STATUS)
            minutes = status.attributes.get("snooze_minutes", 15) if status else 15
            actions = [
                {"action": "LEAK_LISTENER_ACK:" + incident, "title": "Acknowledge"},
                {"action": "LEAK_LISTENER_SNOOZE:" + incident, "title": f"Snooze {minutes} min"},
                {"action": "LEAK_LISTENER_LIGHTS:" + incident, "title": "Silence lights"},
            ]
        # HA persistent safety record remains active regardless of rule state.
        destinations = ["Home Assistant persistent notice"]
        jobs = [self.call("persistent_notification", "create", {
            "notification_id": pid, "title": title, "message": message + f"\n\n[Open Leak Listener]({PATH})"})]
        mobile_message = message + ("\n\nExpand this notification to acknowledge, snooze or silence lights." if n.get("critical") and incident else "")
        for service in cfg.get("phone", []) if "phone" in channels else []:
            data = {"url": PATH, "clickAction": PATH, "tag": tag, "actions": actions}
            if n.get("critical"):
                data["push"] = {"sound": {"name": "default", "critical": 1, "volume": 1.0}}
            destinations.append("Phone: " + service)
            jobs.append(self.call("notify", service, {"title": title, "message": mobile_message, "data": data}))
        for service in cfg.get("tablet", []) if "tablet" in channels else []:
            if "phone" not in channels or service not in cfg.get("phone", []):
                destinations.append("Tablet: " + service)
                jobs.append(self.call("notify", service, {"title": title, "message": mobile_message,
                    "data": {"clickAction": PATH, "url": PATH, "tag": tag, "actions": actions}}))
        for service in cfg.get("text", []) if "text" in channels else []:
            destinations.append("Text: " + service)
            jobs.append(self.call("notify", service, {"message": message}))
        if "voice" in channels and kind in {"leak", "reminder", "restart", "dry", "test"}:
            for service in cfg.get("voice", []):
                destinations.append("Alexa: " + service)
                jobs.append(self.call("notify", service, {"message": message, "data": {"type": "announce"}}))
        if "lights" in channels and cfg.get("flash_enabled") and cfg.get("lights") and kind in {"leak","reminder","restart"} and n.get("flash_allowed"):
            # Check current state again in case acknowledgment arrived after event emission.
            status = self.hass.states.get(STATUS)
            active = status.attributes.get("active_incidents", {}) if status else {}
            inc = active.get(n.get("entity_id"), {})
            if inc.get("id") == incident and not inc.get("lights_muted") and not inc.get("acknowledged"):
                destinations.append("Lights: " + ", ".join(cfg["lights"]))
                jobs.append(self.call("light", "turn_on", {"entity_id": cfg["lights"], "flash": "short"}))
        if manual_test and n.get("test_lights") and "lights" in channels and cfg.get("flash_enabled") and cfg.get("lights"):
            destinations.append("Lights: " + ", ".join(cfg["lights"]))
            jobs.append(self.call("light", "turn_on", {"entity_id": cfg["lights"], "flash": "short"}))
        results = await asyncio.gather(*jobs)
        return [{"destination": name, "accepted": ok} for name, ok in zip(destinations, results)]

    async def test_rule(self, rule_id, test_lights=False):
        rule = self.rules.rules.get(rule_id)
        if not rule or rule["status"] == "deleted":
            raise ValueError("Reinstall the rule before testing it")
        kind = "health" if rule_id == "watchdog" else rule_id
        return await self.deliver({"kind": kind, "rule_id": rule_id, "entity_id": "rule_test_" + rule_id,
            "title": "TEST — " + rule["label"], "message": "TEST ONLY: " + rule["description"] + " No actual leak or sensor fault is implied.",
            "critical": False, "flash_allowed": False, "manual_test": True, "test_lights": test_lights})

    async def watchdog(self, now):
        status = self.hass.states.get(STATUS)
        bad = not status or status.state in {"unavailable", "unknown"} or (now - status.last_reported).total_seconds() > 180
        if bad == self.watchdog_warned:
            return
        self.watchdog_warned = bad
        await self.deliver({"kind": "health" if bad else "health_clear", "rule_id": "watchdog", "entity_id": "monitoring_engine",
            "title": "Leak Listener monitoring engine offline" if bad else "Leak Listener monitoring engine reporting",
            "message": "Protection may be impaired. Check Home Assistant and sensors." if bad else "The monitor is reporting again; verify sensor health.",
            "critical": False, "flash_allowed": False})
