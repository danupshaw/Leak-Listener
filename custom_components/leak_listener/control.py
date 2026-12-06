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
    vol.Required("rule"): str, vol.Required("operation"): vol.In(["pause", "resume", "delete", "reinstall", "customize"]),
    vol.Optional("channels"): [str], vol.Optional("prefix"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def rule_change(hass, connection, msg):
    monitor = monitor_or_error(hass, connection, msg)
    if not monitor:
        return
    try:
        async with monitor.lock:
            await monitor.delivery.rules.change(msg["rule"], msg["operation"], msg.get("channels"), msg.get("prefix"))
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

@callback
def register(hass):
    if hass.data.get("leak_listener_control_registered"):
        return
    for handler in (rule_change, photo_get, photo_change):
        websocket_api.async_register_command(hass, handler)
    hass.data["leak_listener_control_registered"] = True
