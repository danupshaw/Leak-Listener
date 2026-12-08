"""Leak Listener: local discovery, incident tracking and health monitoring."""
from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import timedelta
import logging
import time
import uuid

import voluptuous as vol
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.exceptions import HomeAssistantError
from .delivery import Delivery
from . import panel, control, buttons, battery
from .photos import Photos
from .history import History

DOMAIN = "leak_listener"
STATUS = "sensor.leak_listener_status"
EVENT = "leak_listener_alert"
_LOGGER = logging.getLogger(__name__)
BAD = {"unknown", "unavailable"}
CONFIG_SCHEMA = vol.Schema({
    DOMAIN: vol.Schema({
        vol.Optional("battery_threshold", default=20): vol.All(vol.Coerce(float), vol.Range(min=0,max=100)),
        vol.Optional("reminder_minutes", default=5): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440)),
        vol.Optional("snooze_minutes", default=15): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440)),
        vol.Optional("offline_minutes", default=10): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440)),
        vol.Optional("stale_hours", default=48): vol.All(vol.Coerce(float), vol.Range(min=0,max=720)),
        vol.Optional("exclude", default=[]): vol.All(cv.ensure_list, [cv.entity_id]),
    })
}, extra=vol.ALLOW_EXTRA)

DEFAULT_CONFIG = {"battery_threshold": 20, "critical_battery_threshold": 5, "reminder_minutes": 5, "snooze_minutes": 15, "offline_minutes": 10,
                  "stale_hours": 48, "exclude": []}

async def async_setup(hass, config):
    # Retain the old YAML installation path; do not start two monitors.
    if DOMAIN in config and not hass.config_entries.async_entries(DOMAIN):
        monitor = Monitor(hass, config[DOMAIN])
        await monitor.load()
        hass.data[DOMAIN] = monitor
        monitor.register()
    return True

async def async_setup_entry(hass, entry):
    if DOMAIN in hass.data:
        raise HomeAssistantError("Remove the legacy Leak Listener YAML package and restart before GUI setup.")
    monitor = Monitor(hass, DEFAULT_CONFIG)
    delivery = Delivery(hass, entry)
    monitor.delivery = delivery
    monitor.photos = Photos(hass)
    await monitor.load()
    await delivery.rules.load()
    await monitor.photos.load()
    control.register(hass)
    await panel.register(hass)
    hass.data[DOMAIN] = monitor
    entry.runtime_data = (monitor, delivery)
    delivery.start()
    monitor.register()
    return True

async def async_unload_entry(hass, entry):
    monitor, delivery = entry.runtime_data
    await monitor.stop()
    await delivery.stop()
    panel.remove(hass)
    hass.data.pop(DOMAIN, None)
    return True


class Monitor:
    def __init__(self, hass, config):
        self.hass = hass
        self.config = {**DEFAULT_CONFIG, **config}
        self.store = Store(hass, 1, DOMAIN)
        self.lock = asyncio.Lock()
        self.data = {"incidents": {}, "health": {}, "tests": {}, "pending": {}, "history": [], "known": {}, "settings": {}}
        self.started = time.time()
        self.unsubscribe = None
        self.watched = set()
        self.rows = {}
        self.running = False
        self.task = None
        self.dirty = False
        self.edges = []
        self.startup_recheck = set()
        self.unsubs = []
        self.start_task = None
        self.delivery = None
        self.photos = None
        self.archive = History(hass.config.path(".storage", "leak_listener_history.sqlite3"))
        self.archive_ready = False
        self.button_unsub = None
        self.native_button_unsubs = []
        self.native_button_task = None
        self.button_binding_errors = []

    async def load(self):
        stored = await self.store.async_load()
        if isinstance(stored, dict):
            self.data.update(stored)
        self.startup_recheck = set(self.data["incidents"])
        self.config.update(self.data.get("settings", {}))
        self.data.setdefault("hidden_sensors", [])
        self.data.setdefault("battery_snoozes", {})
        self.data.setdefault("battery_health", {})
        self.data.setdefault("button_controls", {"snooze_entity": "", "snooze_event": "", "ack_entity": "", "ack_event": "", "minutes": 15})
        try:
            await self.hass.async_add_executor_job(self.archive.initialize)
            await self.hass.async_add_executor_job(self.archive.append, self.data["history"])
            self.archive_ready = True
        except Exception:
            _LOGGER.exception("Leak Listener archive initialization failed; retaining recent events")

    def register(self):
        entity_schema = vol.Schema({vol.Required("entity_id"): cv.entity_id})
        incident_schema = vol.Schema({vol.Required("entity_id"): cv.entity_id,
                                      vol.Required("incident_id"): cv.string})
        for action in ("acknowledge", "silence_lights", "retire_incident", "resume_incident"):
            self.hass.services.async_register(DOMAIN, action, self.command, schema=incident_schema)
        self.hass.services.async_register(DOMAIN, "snooze", self.command, schema=incident_schema.extend({vol.Optional("minutes"): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440))}))
        self.hass.services.async_register(DOMAIN, "control_active_alarms", self.button_service, schema=vol.Schema({vol.Required("operation"): vol.In(["snooze", "acknowledge"]), vol.Optional("minutes"): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440))}))
        self.hass.services.async_register(DOMAIN, "start_test", self.command, schema=entity_schema)
        self.hass.services.async_register(DOMAIN, "cancel_test", self.command, schema=entity_schema)
        self.hass.services.async_register(DOMAIN, "test_notification", self.command, schema=vol.Schema({}))
        self.hass.services.async_register(DOMAIN, "configure", self.command, schema=vol.Schema({
            vol.Optional("battery_threshold"): vol.All(vol.Coerce(float), vol.Range(min=0,max=100)),
            vol.Optional("critical_battery_threshold"): vol.All(vol.Coerce(float), vol.Range(min=0,max=100)),
            vol.Optional("reminder_minutes"): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440)),
            vol.Optional("snooze_minutes"): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440)),
            vol.Optional("offline_minutes"): vol.All(vol.Coerce(int), vol.Range(min=1,max=1440)),
            vol.Optional("stale_hours"): vol.All(vol.Coerce(float), vol.Range(min=0,max=720)),
        }))
        self.unsubs.append(self.hass.bus.async_listen("mobile_app_notification_action", self.mobile_action))
        if self.hass.is_running:
            self.start(None)
        else:
            self.unsubs.append(self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, self.start))

    @callback
    def start(self, event):
        self.running = True
        self.bind_buttons()
        self.native_button_task = self.hass.async_create_task(self.start_native_buttons())
        for event_type in ("entity_registry_updated", "device_registry_updated", "area_registry_updated"):
            self.unsubs.append(self.hass.bus.async_listen(event_type, self.changed))
        self.start_task = self.hass.async_create_task(self.scan(restarting=True))
        self.unsubs.append(async_track_time_interval(self.hass, self.changed, timedelta(seconds=30)))

    async def stop(self):
        self.running = False
        if self.button_unsub:
            self.button_unsub()
            self.button_unsub = None
        for unsub in self.unsubs:
            unsub()
        self.unsubs.clear()
        if self.unsubscribe:
            self.unsubscribe()
            self.unsubscribe = None
        for task in (self.start_task, self.task, self.native_button_task):
            if task and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        for unsub in self.native_button_unsubs:
            unsub()
        self.native_button_unsubs.clear()
        for service in ("acknowledge", "silence_lights", "snooze", "retire_incident",
                        "start_test", "cancel_test", "test_notification", "configure", "resume_incident", "control_active_alarms"):
            self.hass.services.async_remove(DOMAIN, service)
        self.hass.states.async_remove(STATUS)

    @callback
    def bind_buttons(self):
        if self.button_unsub:
            self.button_unsub()
            self.button_unsub = None
        cfg = self.data["button_controls"]
        entities = [eid for eid in {cfg.get(k) for k in ("snooze_entity", "ack_entity")} if eid and eid.startswith("event.")]
        if self.running and entities:
            self.button_unsub = async_track_state_change_event(self.hass, entities, self.button_pressed)

    async def start_native_buttons(self):
        async with self.lock:
            await self.bind_native_buttons()
            self.publish()

    async def bind_native_buttons(self):
        for unsub in self.native_button_unsubs:
            unsub()
        self.native_button_unsubs.clear()
        self.button_binding_errors = []
        if not self.running:
            return
        cfg = self.data["button_controls"]
        for role in ("snooze", "ack"):
            entity, press = cfg.get(role+"_entity", ""), cfg.get(role+"_event", "")
            if not entity.startswith("device:"):
                continue
            operation = "acknowledge" if role == "ack" else "snooze"
            def action_for(role, entity, press, operation):
                # Suppress startup/subscription replay; Zigbee action topics should not retain presses.
                armed_after = time.monotonic() + 3
                @callback
                def pressed(variables, context=None):
                    active = self.data["button_controls"]
                    if not self.running or time.monotonic() < armed_after or active.get(role+"_entity") != entity or active.get(role+"_event") != press:
                        return
                    ids = {eid: inc["id"] for eid, inc in self.data["incidents"].items() if not inc.get("acknowledged")}
                    if ids:
                        self.hass.async_create_task(self.apply_button(operation, active["minutes"], ids))
                return pressed
            try:
                unsub = await buttons.attach(self.hass, entity, press, action_for(role, entity, press, operation))
                if not self.running:
                    unsub()
                    return
                self.native_button_unsubs.append(unsub)
            except Exception:
                self.button_binding_errors.append(role + ": could not attach selected device trigger; reselect and save")
                _LOGGER.exception("Could not attach Leak Listener physical button (%s)", role)

    @callback
    def button_pressed(self, event):
        old = event.data.get("old_state")
        new = event.data.get("new_state")
        if not new or (old and old.state == new.state) or new.state in BAD or new.attributes.get("restored"):
            return
        # Event entities use timestamps; ignore restored or stale events.
        try:
            from homeassistant.util.dt import parse_datetime
            timestamp = parse_datetime(new.state)
            if timestamp is None or abs(time.time() - timestamp.timestamp()) > 10:
                return
        except (ValueError, TypeError):
            return
        cfg = self.data["button_controls"]
        event_type = new.attributes.get("event_type")
        if new.entity_id == cfg.get("ack_entity") and event_type == cfg.get("ack_event"):
            operation = "acknowledge"
        elif new.entity_id == cfg.get("snooze_entity") and event_type == cfg.get("snooze_event"):
            operation = "snooze"
        else:
            return
        # Snapshot IDs at press time; never suppress a future incident.
        ids = {eid: inc["id"] for eid, inc in self.data["incidents"].items() if not inc.get("acknowledged")}
        self.hass.async_create_task(self.apply_button(operation, cfg["minutes"], ids))

    async def button_service(self, call):
        ids = {eid: inc["id"] for eid, inc in self.data["incidents"].items() if not inc.get("acknowledged")}
        await self.apply_button(call.data["operation"], call.data.get("minutes", self.data["button_controls"]["minutes"]), ids)

    async def apply_button(self, operation, minutes, ids):
        async with self.lock:
            now = time.time()
            count = 0
            for eid, incident_id in ids.items():
                inc = self.data["incidents"].get(eid)
                if not inc or inc["id"] != incident_id or inc.get("acknowledged"):
                    continue
                if operation == "acknowledge":
                    inc["acknowledged"] = True
                    inc["lights_muted"] = True
                else:
                    inc["snooze_until"] = now + minutes * 60
                row = self.rows.get(eid) or {"entity_id": eid, "name": inc["name"], "area": inc["area"]}
                self.log(operation, row, now, "Physical button / active alarms" + (f"; {minutes} minutes" if operation == "snooze" else ""))
                count += 1
            if count:
                await self.save()
                self.publish()

    @callback
    def changed(self, event):
        # Preserve even brief wet/dry transitions before reconciliation runs.
        if getattr(event, "event_type", None) == "state_changed":
            eid = event.data.get("entity_id")
            new = event.data.get("new_state")
            old = event.data.get("old_state")
            if eid in self.rows and new and (not old or old.state != new.state):
                self.edges.append((eid, new.state, new.last_changed.timestamp()))
        self.dirty = True
        if self.running and (self.task is None or self.task.done()):
            self.task = self.hass.async_create_task(self.drain())

    async def drain(self):
        while self.dirty:
            self.dirty = False
            await self.scan()

    def discover(self):
        hass = self.hass
        registry = er.async_get(hass)
        devices = dr.async_get(hass)
        entries = registry.entities
        excluded = set(self.config["exclude"])
        # Registry includes an enabled sensor even if its state is missing.
        ids = {s.entity_id for s in hass.states.async_all("binary_sensor")
               if s.attributes.get("device_class") == "moisture"}
        ids.update(e.entity_id for e in entries.values()
                   if e.domain == "binary_sensor"
                   and (e.device_class or e.original_device_class) == "moisture")
        result = {}
        for eid in sorted(ids - excluded):
            entry = registry.async_get(eid)
            if entry and entry.disabled_by is not None:
                continue
            state = hass.states.get(eid)
            device = devices.async_get(entry.device_id) if entry and entry.device_id else None
            siblings = er.async_entries_for_device(registry, device.id) if device else []
            batteries, low_flags, reports = [], [], []
            watch = {eid}
            for sibling in siblings:
                if sibling.disabled_by is not None:
                    continue
                sid = sibling.entity_id
                ss = hass.states.get(sid)
                dc = sibling.device_class or sibling.original_device_class or (ss.attributes.get("device_class") if ss else None)
                if dc == "battery" and sibling.domain == "sensor":
                    batteries.append(sid)
                    watch.add(sid)
                elif dc == "battery" and sibling.domain == "binary_sensor":
                    low_flags.append(sid)
                    watch.add(sid)
                if ss and ss.state not in BAD and not ss.attributes.get("restored"):
                    reports.append(ss.last_reported.timestamp())
            if state and state.state not in BAD and not state.attributes.get("restored"):
                reports.append(state.last_reported.timestamp())
            area_id = (entry.area_id if entry else None) or (device.area_id if device else None)
            from homeassistant.helpers import area_registry as ar
            area = ar.async_get(hass).async_get_area(area_id) if area_id else None
            name = state.name if state else (entry.name or entry.original_name or eid if entry else eid)
            battery = []
            for bid in sorted(batteries):
                bs = hass.states.get(bid)
                try:
                    value = float(bs.state) if bs else None
                    if value is not None and not 0 <= value <= 100:
                        value = None
                except (ValueError, TypeError):
                    value = None
                battery.append({"entity_id": bid, "value": value})
            result[eid] = {
                "entity_id": eid, "name": name, "area": area.name if area else "Unassigned",
                "photo_key": getattr(entry, "id", None) or eid,
                "state": state.state if state else "unavailable",
                "batteries": battery, "low_flag": any(hass.states.is_state(i, "on") for i in low_flags),
                "last_reported": max(reports, default=None), "watch": watch,
            }
        return result

    def event(self, kind, row, now, incident=None, detail=""):
        inc = incident or {}
        label = "TEST — " if inc.get("test") else ""
        location = f"{row['name']} — {row['area']}"
        title = {
            "leak": "WATER LEAK DETECTED", "reminder": "WATER LEAK STILL ACTIVE",
            "restart": "WATER LEAK ACTIVE AFTER RESTART", "dry": "Leak sensor dry again",
            "health": "Leak sensor health warning", "health_clear": "Leak sensor health restored",
            "test": "Leak Listener notification TEST", "removed": "Leak monitoring coverage changed",
            "retired": "Removed leak incident manually retired",
        }[kind]
        message = f"{label}{title}: {location}"
        if detail:
            message += f". {detail}"
        return {"kind": kind, "entity_id": row["entity_id"], "name": row["name"],
                "area": row["area"], "title": label + title, "message": message,
                "incident_id": inc.get("id", ""), "test": bool(inc.get("test") or kind == "test"),
                "flash_allowed": bool(inc and not inc.get("lights_muted") and not inc.get("acknowledged") and not inc.get("test")),
                "critical": kind in {"leak", "reminder", "restart", "test"}, "timestamp": now}

    def log(self, kind, row, now, detail=""):
        self.data["history"].insert(0, {"kind": kind, "name": row["name"], "area": row["area"],
                                        "entity_id": row["entity_id"], "timestamp": now, "detail": detail})
        # Keep events until successfully archived by save().

    async def save(self):
        try:
            if not self.archive_ready:
                await self.hass.async_add_executor_job(self.archive.initialize)
                self.archive_ready = True
            await self.hass.async_add_executor_job(self.archive.append, self.data["history"])
            del self.data["history"][100:]
        except Exception:
            self.archive_ready = False
            _LOGGER.exception("Leak Listener archive write failed; retaining unarchived events")
        try:
            await self.store.async_save(self.data)
        except Exception:
            _LOGGER.exception("Leak Listener could not persist state; alerts continue")

    async def scan(self, restarting=False):
        async with self.lock:
            await self.scan_locked(restarting)

    async def scan_locked(self, restarting=False):
        now = time.time()
        events = []
        rows = self.discover()
        old_rows = self.rows
        self.rows = rows
        watch = set().union(*(r["watch"] for r in rows.values()))
        if watch != self.watched:
            if self.unsubscribe:
                self.unsubscribe()
                self.unsubscribe = None
            if watch:
                self.unsubscribe = async_track_state_change_event(self.hass, list(watch), self.changed)
            self.watched = watch
        incidents = self.data["incidents"]
        health = self.data["health"]
        battery_health = self.data.setdefault("battery_health", {})
        snoozes = self.data.setdefault("battery_snoozes", {})
        pending = self.data["pending"]
        changed = False
        # Missing or disabled coverage is not proof of a dry sensor.
        known = {eid: {k: row[k] for k in ("entity_id", "name", "area")} for eid, row in rows.items()}
        for eid in set(self.data["known"]) - set(known) - set(incidents):
            old = self.data["known"][eid]
            events.append(self.event("removed", old, now, detail="Sensor removed or disabled; monitoring coverage changed."))
            self.log("removed", old, now, "Sensor no longer monitored")
        if known != self.data["known"]:
            self.data["known"] = known
            changed = True
        for eid in set(incidents) - set(rows):
            inc = incidents[eid]
            if not inc.get("missing"):
                inc["missing"] = True
                row = old_rows.get(eid, {"entity_id": eid, "name": inc["name"], "area": inc["area"]})
                events.append(self.event("removed", row, now, inc, "Previously wet sensor removed or disabled; verify the leak manually."))
                self.log("removed", row, now, "Wet sensor removed or disabled; verify manually")
                changed = True
        for eid in set(health) - set(rows):
            del health[eid]
            changed = True
        for eid in set(pending) - set(rows):
            del pending[eid]
            changed = True
        keys = {r["photo_key"] for r in rows.values()}
        for records in (battery_health, snoozes):
            for key in set(records) - keys:
                del records[key]
                changed = True
        # Consume exact captured state edges in order before examining current states.
        edges, self.edges = self.edges, []
        for eid, state, observed_at in edges:
            if eid in rows:
                changed = self.process_incident(eid, rows[eid], state, observed_at, events) or changed
        for eid, row in rows.items():
            state = row["state"]
            changed = self.process_incident(eid, row, state, now, events, restarting) or changed

            key = row["photo_key"]
            # Split old combined records without discarding their notification cadence.
            legacy = health.get(eid)
            if legacy and "low battery" in legacy["issue"].split(", "):
                battery_health.setdefault(key, {"last_alert": legacy["last_alert"], "critical": False})
                remaining = [i for i in legacy["issue"].split(", ") if i != "low battery"]
                if remaining:
                    legacy["issue"] = ", ".join(remaining)
                else:
                    del health[eid]
                changed = True
            before, old_snooze = battery_health.get(key), snoozes.get(key)
            after, next_snooze, reason = battery.evaluate(row, self.config, before, old_snooze, now)
            for records, old, new in ((battery_health, before, after), (snoozes, old_snooze, next_snooze)):
                if old != new:
                    if new is None:
                        records.pop(key, None)
                    else:
                        records[key] = new
                    changed = True
            if reason:
                kind = "health_clear" if reason == "recovered" else "health"
                detail = {"recovered": "Battery warning cleared; battery level recovered.",
                          "critical": "Critical battery level — snooze overridden. Replace battery promptly.",
                          "low": "Low battery — check or replace battery."}[reason]
                notice = self.event(kind, row, now, detail=detail)
                notice["notification_key"] = "battery_" + key
                if reason == "critical":
                    notice["title"] = "Leak sensor critical battery"
                events.append(notice)
                self.log(kind, row, now, detail)
            issue = []
            if row["batteries"] and all(b["value"] is None for b in row["batteries"]):
                issue.append("battery unavailable")
            if not row["batteries"]:
                issue.append("no battery percentage entity")
            if state not in {"on", "off"}:
                issue.append("sensor unavailable")
            stale = self.config["stale_hours"]*3600
            if stale and now-self.started > stale and (row["last_reported"] is None or now-row["last_reported"] > stale):
                issue.append("no recent sensor updates")
            previous = health.get(eid)
            if issue:
                signature = ", ".join(issue)
                if not previous or previous["issue"] != signature:
                    previous = {"issue": signature, "since": now, "last_alert": 0}
                    health[eid] = previous
                    changed = True
                delay = self.config["offline_minutes"]*60
                if now-previous["since"] >= delay and (previous["last_alert"] == 0 or now-previous["last_alert"] >= 86400):
                    events.append(self.event("health", row, now, detail=signature))
                    self.log("health", row, now, signature)
                    previous["last_alert"] = now
                    changed = True
            elif previous:
                if previous["last_alert"]:
                    events.append(self.event("health_clear", row, now, detail="Monitoring issue no longer reported."))
                    self.log("health_clear", row, now, "Monitoring issue no longer reported")
                del health[eid]
                changed = True
        if changed:
            await self.save()
        self.publish()
        for event in events:
            self.hass.bus.async_fire(EVENT, event)

    def process_incident(self, eid, row, state, now, events, restarting=False):
        incidents = self.data["incidents"]
        pending = self.data["pending"]
        changed = False
        inc = incidents.get(eid)
        if inc and inc.get("snooze_until", 0) and now >= inc["snooze_until"]:
            inc["snooze_until"] = 0
            changed = True
        test = pending.get(eid)
        if test and now > test["expires"]:
            self.log("test_expired", row, now, "Physical wet/dry test was not completed.")
            del pending[eid]
            test = None
            if inc and inc.get("test"):
                inc["test"] = False
                inc["acknowledged"] = False
                inc["last_alert"] = now
                events.append(self.event("leak", row, now, inc, "Physical test expired without dry confirmation."))
            changed = True
        if state == "on":
            if inc is None:
                self.startup_recheck.discard(eid)
                inc = {"id": uuid.uuid4().hex, "name": row["name"], "area": row["area"],
                       "started": now, "last_alert": now, "acknowledged": False,
                       "lights_muted": False, "snooze_until": 0, "test": bool(test)}
                incidents[eid] = inc
                if test:
                    test["wet"] = True
                events.append(self.event("leak", row, now, inc))
                self.log("leak", row, now, "Physical test" if test else "")
                changed = True
            else:
                if inc.pop("missing", False):
                    changed = True
                restart_due = eid in self.startup_recheck or restarting
                if not inc["acknowledged"] and now >= inc.get("snooze_until", 0) and (restart_due or
                        now-inc["last_alert"] >= self.config["reminder_minutes"]*60):
                    kind = "restart" if restart_due else "reminder"
                    events.append(self.event(kind, row, now, inc))
                    self.log(kind, row, now)
                    inc["last_alert"] = now
                    changed = True
                self.startup_recheck.discard(eid)
        elif state == "off" and inc:
            self.startup_recheck.discard(eid)
            duration = round((now-inc["started"])/60, 1)
            events.append(self.event("dry", row, now, inc, f"Detected for about {duration} minutes; verify the source is resolved."))
            self.log("dry", row, now, f"{duration} minutes")
            del incidents[eid]
            if test and test.get("wet") and inc.get("test"):
                self.data["tests"][eid] = now
                del pending[eid]
                self.log("test_passed", row, now, "Wet and dry transitions observed")
            changed = True
        elif state not in {"on", "off"} and inc and not inc["acknowledged"]:
            if now >= inc.get("snooze_until", 0) and now-inc["last_alert"] >= self.config["reminder_minutes"]*60:
                events.append(self.event("reminder", row, now, inc, "Sensor is now unavailable; leak clearance has NOT been confirmed."))
                self.log("reminder", row, now, "Sensor unavailable; dry not confirmed")
                inc["last_alert"] = now
                changed = True

        return changed

    def publish(self):
        rows = []
        for eid, row in self.rows.items():
            item = {k:v for k,v in row.items() if k != "watch"}
            item["incident"] = self.data["incidents"].get(eid)
            values = [b["value"] for b in row["batteries"] if b["value"] is not None]
            critical_at = self.config.get("critical_battery_threshold", 5)
            critical = bool(critical_at and values and min(values) <= critical_at)
            low = critical or row["low_flag"] or bool(values and min(values) < self.config["battery_threshold"])
            item["battery_warning"] = "critical" if critical else "low" if low else ""
            item["battery_snooze"] = self.data.get("battery_snoozes", {}).get(row["photo_key"])
            item["health"] = ", ".join(filter(None, ["critical battery" if critical else "low battery" if low else "", self.data["health"].get(eid, {}).get("issue", "")]))
            item["last_test"] = self.data["tests"].get(eid)
            item["test_pending"] = self.data["pending"].get(eid)
            item["photo_version"] = self.photos.version(row["photo_key"]) if self.photos else None
            rows.append(item)
        active = self.data["incidents"]
        self.hass.states.async_set(STATUS, str(len(active)), deepcopy({
            "friendly_name": "Leak Listener", "icon": "mdi:water-alert",
            "sensors": rows, "active_incidents": active,
            "history": self.data["history"][:100], "archive_ready": self.archive_ready,
            "hidden_sensors": self.data.get("hidden_sensors", []),
            "button_controls": self.data.get("button_controls", {}),
            "button_binding_errors": self.button_binding_errors,
            "entry_id": self.delivery.entry.entry_id if self.delivery else None,
            "battery_threshold": self.config["battery_threshold"],
            "critical_battery_threshold": self.config.get("critical_battery_threshold", 5),
            "reminder_minutes": self.config["reminder_minutes"], "snooze_minutes": self.config.get("snooze_minutes", 15), "offline_minutes": self.config["offline_minutes"],
            "stale_hours": self.config["stale_hours"],
            "rules": self.delivery.rules.snapshot() if self.delivery else [],
            "notification_targets": self.delivery.targets() if self.delivery else {},
        }))

    async def command(self, call):
        action = call.service
        eid = call.data.get("entity_id")
        async with self.lock:
            now = time.time()
            if action == "configure":
                self.data["settings"].update(call.data)
                self.config.update(call.data)
                await self.save()
                await self.scan_locked()
                return
            if action == "test_notification":
                row = {"entity_id": "test", "name": "Notification test", "area": "Home"}
                self.log("test_notification", row, now)
                await self.save()
                self.publish()
                self.hass.bus.async_fire(EVENT, self.event("test", row, now, detail="No actual water leak is implied."))
                return
            row = self.rows.get(eid)
            if action in {"acknowledge", "silence_lights", "snooze", "retire_incident", "resume_incident"}:
                inc = self.data["incidents"].get(eid)
                if not inc or inc["id"] != call.data["incident_id"]:
                    raise HomeAssistantError("Incident is no longer current")
                row = row or {"entity_id": eid, "name": inc["name"], "area": inc["area"]}
                if action == "retire_incident":
                    if not inc.get("missing") or eid in self.rows:
                        raise HomeAssistantError("Only a removed sensor incident can be retired; verify the source is dry first")
                    del self.data["incidents"][eid]
                    self.startup_recheck.discard(eid)
                    self.hass.bus.async_fire(EVENT, self.event("retired", row, now, inc, "Manually retired after sensor removal; dry state was not observed."))
                elif action == "acknowledge":
                    inc["acknowledged"] = True
                    inc["lights_muted"] = True
                elif action == "silence_lights":
                    inc["lights_muted"] = True
                elif action == "resume_incident":
                    inc["snooze_until"] = 0
                    inc["acknowledged"] = False
                    inc["last_alert"] = now
                else:
                    inc["snooze_until"] = now + call.data.get("minutes", self.config.get("snooze_minutes", 15))*60
                    inc["acknowledged"] = False
                self.log(action, row, now, f"Until {inc['snooze_until']}" if action == "snooze" else "")
            elif action == "start_test":
                if not row or row["state"] != "off" or eid in self.data["incidents"] or eid in self.data["pending"]:
                    raise HomeAssistantError("Start a physical test only with a dry monitored sensor")
                self.data["pending"][eid] = {"expires": now+900, "wet": False}
                self.log("test_started", row, now)
            elif action == "cancel_test":
                if eid in self.data["pending"]:
                    del self.data["pending"][eid]
                inc = self.data["incidents"].get(eid)
                if inc and inc.get("test"):
                    inc["test"] = False
                    inc["acknowledged"] = False
                    inc["last_alert"] = now
                    self.hass.bus.async_fire(EVENT, self.event("leak", row, now, inc, "Physical test canceled while wet."))
            await self.save()
            self.publish()

    async def mobile_action(self, event):
        value = event.data.get("action", "")
        if not isinstance(value, str) or not value.startswith("LEAK_LISTENER_"):
            return
        parts = value.split(":", 1)
        if len(parts) != 2:
            return
        action = {"LEAK_LISTENER_ACK": "acknowledge", "LEAK_LISTENER_SNOOZE": "snooze",
                  "LEAK_LISTENER_LIGHTS": "silence_lights"}.get(parts[0])
        if not action:
            return
        eid = next((k for k,v in self.data["incidents"].items() if v["id"] == parts[1]), None)
        if eid:
            try:
                await self.hass.services.async_call(DOMAIN, action, {"entity_id": eid, "incident_id": parts[1]}, blocking=True)
            except HomeAssistantError:
                _LOGGER.info("Ignored stale Leak Listener notification action")
