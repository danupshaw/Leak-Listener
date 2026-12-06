"""Authenticated dashboard management commands."""
import asyncio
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

@callback
def register(hass):
    if hass.data.get("leak_listener_control_registered"):
        return
    for handler in (rule_change, photo_get, photo_change, selection_change, history_page):
        websocket_api.async_register_command(hass, handler)
    hass.data["leak_listener_control_registered"] = True
