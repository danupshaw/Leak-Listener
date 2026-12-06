"""Notification routing for GUI-installed Leak Listener."""
from __future__ import annotations
import asyncio
import logging
from datetime import timedelta
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.exceptions import HomeAssistantError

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
        name = str(n.get("entity_id", "monitoring_engine")).replace(".", "_")
        tag = "leak-listener-" + (incident or name)
        pid = "leak_listener_" + (incident or name)
        title, message = n["title"], n["message"]
        actions = [{"action": "URI", "title": "Open Leak Listener", "uri": PATH}]
        if n.get("critical") and incident:
            actions += [
                {"action": "LEAK_LISTENER_ACK:" + incident, "title": "Acknowledge"},
                {"action": "LEAK_LISTENER_LIGHTS:" + incident, "title": "Silence lights"},
                {"action": "LEAK_LISTENER_SNOOZE:" + incident, "title": "Remind me later"},
            ]
        jobs = [self.call("persistent_notification", "create", {
            "notification_id": pid, "title": title, "message": message + f"\n\n[Open Leak Listener]({PATH})"})]
        for service in cfg.get("phone", []):
            data = {"url": PATH, "tag": tag, "actions": actions}
            if n.get("critical"):
                data["push"] = {"sound": {"name": "default", "critical": 1, "volume": 1.0}}
            jobs.append(self.call("notify", service, {"title": title, "message": message, "data": data}))
        for service in cfg.get("tablet", []):
            if service not in cfg.get("phone", []):
                jobs.append(self.call("notify", service, {"title": title, "message": message,
                    "data": {"clickAction": PATH, "url": PATH, "tag": tag, "actions": actions}}))
        for service in cfg.get("text", []):
            jobs.append(self.call("notify", service, {"message": message}))
        if kind in {"leak", "reminder", "restart", "dry", "test"}:
            for service in cfg.get("voice", []):
                jobs.append(self.call("notify", service, {"message": message, "data": {"type": "announce"}}))
        if cfg.get("flash_enabled") and cfg.get("lights") and kind in {"leak","reminder","restart"} and n.get("flash_allowed"):
            # Check current state again in case acknowledgment arrived after event emission.
            status = self.hass.states.get(STATUS)
            active = status.attributes.get("active_incidents", {}) if status else {}
            inc = active.get(n.get("entity_id"), {})
            if inc.get("id") == incident and not inc.get("lights_muted") and not inc.get("acknowledged"):
                jobs.append(self.call("light", "turn_on", {"entity_id": cfg["lights"], "flash": "short"}))
        await asyncio.gather(*jobs)

    async def watchdog(self, now):
        status = self.hass.states.get(STATUS)
        bad = not status or status.state in {"unavailable", "unknown"} or (now - status.last_reported).total_seconds() > 180
        if bad == self.watchdog_warned:
            return
        self.watchdog_warned = bad
        await self.deliver({"kind": "health" if bad else "health_clear", "entity_id": "monitoring_engine",
            "title": "Leak Listener monitoring engine offline" if bad else "Leak Listener monitoring engine reporting",
            "message": "Protection may be impaired. Check Home Assistant and sensors." if bad else "The monitor is reporting again; verify sensor health.",
            "critical": False, "flash_allowed": False})
