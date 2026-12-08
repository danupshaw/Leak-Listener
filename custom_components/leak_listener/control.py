"""Authenticated dashboard management commands."""
import asyncio
from . import buttons, battery
import time
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import callback

DOMAIN = "leak_listener"

def monitor_or_error(hass, connection, msg):
    monitor = hass.data.get(DOMAIN)
    if not monitor or not getattr(monitor, "delivery", None):
        connection.send_error(msg["id"], "not_ready", "Leak Listener GUI integration is not running")
        return None
    return monitor

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/rule/change",
    vol.Required("rule"): str, vol.Required("operation"): vol.In(["pause", "resume", "delete", "reinstall", "customize", "snooze"]),
    vol.Optional("channels"): [str], vol.Optional("prefix"): str,
    vol.Optional("minutes"): vol.All(int, vol.Range(min=1,max=1440))})
@websocket_api.require_admin
@websocket_api.async_response
async def rule_change(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    try:
        async with monitor.lock:
            await monitor.delivery.rules.change(msg["rule"], msg["operation"], msg.get("channels"), msg.get("prefix"), msg.get("minutes"))
            monitor.publish()
    except (ValueError, OSError) as err:
        connection.send_error(msg["id"], "invalid_rule", str(err))
        return
    connection.send_result(msg["id"])

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/photo/get", vol.Required("key"): str})
@websocket_api.async_response
async def photo_get(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    if not any(r["photo_key"] == msg["key"] for r in monitor.rows.values()):
        connection.send_error(msg["id"], "not_found", "Sensor not found")
        return
    connection.send_result(msg["id"], monitor.photos.get(msg["key"]))

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/photo/change", vol.Required("key"): str,
    vol.Required("operation"): vol.In(["save", "delete"]), vol.Optional("jpeg"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def photo_change(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    try:
        async with monitor.lock:
            if not any(r["photo_key"] == msg["key"] for r in monitor.rows.values()):
                raise ValueError("Sensor not found")
            if msg["operation"] == "save":
                await monitor.photos.save(msg["key"], msg.get("jpeg"))
            else:
                await monitor.photos.remove(msg["key"])
            monitor.publish()
    except (ValueError, OSError) as err:
        connection.send_error(msg["id"], "invalid_photo", str(err))
        return
    connection.send_result(msg["id"])

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/selection/change",
    vol.Required("operation"): vol.In(["hide","show","all","none"]), vol.Optional("key"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def selection_change(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    async with monitor.lock:
        keys = {r["photo_key"] for r in monitor.rows.values()}
        hidden = set(monitor.data.get("hidden_sensors", []))
        op = msg["operation"]
        if op == "all":
            hidden.clear()
        elif op == "none":
            hidden.update(keys)
        elif msg.get("key") not in keys:
            connection.send_error(msg["id"], "not_found", "Sensor not found")
            return
        elif op == "hide":
            hidden.add(msg["key"])
        else:
            hidden.discard(msg["key"])
        monitor.data["hidden_sensors"] = sorted(hidden)
        await monitor.save()
        monitor.publish()
    connection.send_result(msg["id"])

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/history/page",
    vol.Optional("limit", default=100): vol.All(int, vol.Range(min=1,max=1000)),
    vol.Optional("before"): vol.All(int, vol.Range(min=1)),
    vol.Optional("snapshot"): vol.All(int, vol.Range(min=0)),
    vol.Optional("kind"): str})
@websocket_api.async_response
async def history_page(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    if not monitor.archive_ready:
        connection.send_error(msg["id"], "archive_unavailable", "History archive is temporarily unavailable; recent events are retained")
        return
    try:
        result = await hass.async_add_executor_job(monitor.archive.page, msg["limit"], msg.get("before"), msg.get("snapshot"), msg.get("kind"))
    except Exception:
        connection.send_error(msg["id"], "archive_error", "Could not read the history archive")
        return
    connection.send_result(msg["id"], result)

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/rule/test",
    vol.Required("rule"): str, vol.Optional("test_lights", default=False): bool})
@websocket_api.require_admin
@websocket_api.async_response
async def rule_test(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    try:
        result = await monitor.delivery.test_rule(msg["rule"], msg["test_lights"])
        async with monitor.lock:
            monitor.log("rule_test", {"entity_id": "rule_test_" + msg["rule"], "name": monitor.delivery.rules.rules[msg["rule"]]["label"], "area": "Home"}, __import__("time").time(), f"{sum(r['accepted'] for r in result)}/{len(result)} service calls accepted; receipt not verified")
            await monitor.save()
            monitor.publish()
        connection.send_result(msg["id"], result)
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_test", str(err))

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/buttons/list"})
@websocket_api.require_admin
@websocket_api.async_response
async def buttons_list(hass, connection, msg):
    if not monitor_or_error(hass, connection, msg):
        return
    try:
        result = await buttons.choices(hass)
    except Exception as err:
        connection.send_error(msg["id"], "button_discovery_failed", str(err))
        return
    connection.send_result(msg["id"], result)

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/buttons/configure",
    vol.Required("snooze_entity"): str, vol.Required("snooze_event"): str,
    vol.Required("ack_entity"): str, vol.Required("ack_event"): str,
    vol.Required("minutes"): vol.All(int, vol.Range(min=1,max=1440))})
@websocket_api.require_admin
@websocket_api.async_response
async def buttons_configure(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    cfg = {k: msg[k] for k in ("snooze_entity","snooze_event","ack_entity","ack_event","minutes")}
    native = {}
    if any(cfg[role+"_entity"].startswith("device:") for role in ("snooze","ack")):
        try:
            native = {r["id"]: {p["id"] for p in r["presses"]} for r in await buttons.choices(hass) if r["id"].startswith("device:")}
        except Exception as err:
            connection.send_error(msg["id"], "button_discovery_failed", str(err))
            return
    for role in ("snooze","ack"):
        eid, event_type = cfg[role+"_entity"], cfg[role+"_event"]
        if not eid and not event_type:
            continue
        state = hass.states.get(eid) if eid.startswith("event.") else None
        if not (event_type in native.get(eid, set()) if eid.startswith("device:") else state and event_type in state.attributes.get("event_types", [])):
            connection.send_error(msg["id"], "invalid_button", "Choose an existing button and supported press type")
            return
    if cfg["snooze_entity"] and (cfg["snooze_entity"],cfg["snooze_event"]) == (cfg["ack_entity"],cfg["ack_event"]):
        connection.send_error(msg["id"], "duplicate_button", "Choose distinct presses for snooze and acknowledge")
        return
    async with monitor.lock:
        monitor.data["button_controls"] = cfg
        monitor.bind_buttons()
        await monitor.bind_native_buttons()
        await monitor.save()
        monitor.publish()
    connection.send_result(msg["id"], {"errors": monitor.button_binding_errors})

@websocket_api.websocket_command({vol.Required("type"): "leak_listener/battery/snooze",
    vol.Required("key"): str, vol.Required("operation"): vol.In(["snooze", "resume"]),
    vol.Optional("minutes"): vol.All(int, vol.Range(min=1, max=525600)),
    vol.Optional("level"): vol.All(int, vol.Range(min=0, max=99))})
@websocket_api.require_admin
@websocket_api.async_response
async def battery_snooze(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    key = msg["key"]
    async with monitor.lock:
        row = next((r for r in monitor.discover().values() if r["photo_key"] == key), None)
        if not row:
            connection.send_error(msg["id"], "not_found", "Sensor not found")
            return
        records = monitor.data.setdefault("battery_snoozes", {})
        if msg["operation"] == "snooze":
            try:
                records[key] = battery.make_snooze(row, monitor.config, time.time(), msg.get("minutes"), msg.get("level"))
            except ValueError as err:
                connection.send_error(msg["id"], "invalid_snooze", str(err))
                return
            await monitor.save()
            # Only remove the battery-specific persistent notice, never a leak or other fault.
            await hass.services.async_call("persistent_notification", "dismiss",
                {"notification_id": "leak_listener_battery_" + key.replace(".", "_")}, blocking=True)
        elif records.pop(key, None) is not None:
            monitor.data.setdefault("battery_health", {}).pop(key, None)
            await monitor.save()
        await monitor.scan_locked()
    connection.send_result(msg["id"])

@callback
def register(hass):
    if hass.data.get("leak_listener_control_registered"):
        return
    for handler in (rule_change, photo_get, photo_change, selection_change, history_page, rule_test, buttons_list, buttons_configure, battery_snooze):
        websocket_api.async_register_command(hass, handler)
    hass.data["leak_listener_control_registered"] = True
