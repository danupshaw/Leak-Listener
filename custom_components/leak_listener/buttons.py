"""Discover physical press triggers and bind only explicitly selected actions."""
import json
from homeassistant.components.device_automation import DeviceAutomationType, async_get_device_automations
from homeassistant.components.device_automation import trigger as device_trigger
from homeassistant.helpers import device_registry as dr

def press_trigger(trigger):
    """Exclude sensor state changes, switches changing state, and other non-press triggers."""
    domain = trigger.get("domain")
    kind = str(trigger.get("type", "")).lower()
    subtype = trigger.get("subtype")
    if domain not in {"mqtt", "zha", "zwave_js"} or not isinstance(subtype, str) or not subtype:
        return False
    return kind == "action" or any(term in kind for term in ("press", "release", "hold", "scene", "button"))

def trigger_key(trigger):
    return json.dumps({k: trigger[k] for k in ("domain", "type", "subtype")}, sort_keys=True, separators=(",", ":"))

async def choices(hass):
    registry = dr.async_get(hass)
    results = []
    from homeassistant.helpers import entity_registry as er
    entities = er.async_get(hass)
    for state in hass.states.async_all("event"):
        entry = entities.async_get(state.entity_id)
        if not entry or not entry.device_id or entry.disabled_by is not None:
            continue
        types = [t for t in state.attributes.get("event_types", []) if isinstance(t, str)]
        if types:
            results.append({"id": state.entity_id, "label": state.name + " (event entity)",
                            "presses": [{"id": t, "label": t.replace("_", " ")} for t in types]})
    native = await async_get_device_automations(hass, DeviceAutomationType.TRIGGER)
    for device_id, triggers in native.items():
        device = registry.async_get(device_id)
        if not device or device.disabled_by is not None:
            continue
        presses = {}
        for trig in triggers:
            if press_trigger(trig):
                key = trigger_key(trig)
                label = str(trig["subtype"]).replace("_", " ") if trig["type"] == "action" else (str(trig["type"]) + " · " + str(trig["subtype"])).replace("_", " ")
                presses[key] = {"id": key, "label": label}
        if presses:
            name = device.name_by_user or device.name or device_id
            results.append({"id": "device:" + device_id, "label": name + " (device trigger)", "presses": sorted(presses.values(), key=lambda p: p["label"].casefold())})
    return sorted(results, key=lambda r: r["label"].casefold())

async def attach(hass, entity, event, action):
    raw = json.loads(event)
    if set(raw) != {"domain", "type", "subtype"} or not press_trigger(raw):
        raise ValueError("Not a supported physical press trigger")
    config = {"platform": "device", "device_id": entity.removeprefix("device:"), **raw}
    config = await device_trigger.async_validate_trigger_config(hass, config)
    return await device_trigger.async_attach_trigger(hass, config, action,
        {"domain": "leak_listener", "name": "Physical alarm button", "variables": None,
         "trigger_data": {"id": "alarm_button", "idx": "0", "alias": None}})
