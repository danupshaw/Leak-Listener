"""Persist editable notification rules, independent from leak monitoring."""
from copy import deepcopy
import time
from homeassistant.helpers.storage import Store

CHANNELS = ("phone", "tablet", "text", "voice", "lights")
DEFAULT_RULES = {
    "leak": {"label": "New leak", "description": "A sensor first reports water.", "channels": list(CHANNELS)},
    "reminder": {"label": "Leak reminder", "description": "A wet incident remains unacknowledged.", "channels": list(CHANNELS)},
    "restart": {"label": "Restart protection", "description": "An unacknowledged wet incident is found after restart.", "channels": list(CHANNELS)},
    "dry": {"label": "Leak resolved", "description": "A previously wet sensor reports dry.", "channels": ["phone", "tablet", "text", "voice"]},
    "health": {"label": "Sensor health warning", "description": "Low battery, offline sensor or missing sensor updates.", "channels": ["phone", "tablet", "text"]},
    "health_clear": {"label": "Sensor health restored", "description": "A previously reported health problem clears.", "channels": ["phone", "tablet", "text"]},
    "removed": {"label": "Coverage changed", "description": "A sensor is removed or disabled.", "channels": ["phone", "tablet", "text"]},
    "retired": {"label": "Removed incident retired", "description": "A removed sensor incident is manually closed.", "channels": ["phone", "tablet", "text"]},
    "watchdog": {"label": "Monitoring watchdog", "description": "Monitoring engine stops or resumes reporting.", "channels": ["phone", "tablet", "text"]},
    "test": {"label": "Notification test", "description": "Send a clearly labeled test to configured channels.", "channels": ["phone", "tablet", "text", "voice"]},
}

def default_rule(key):
    return {**deepcopy(DEFAULT_RULES[key]), "status": "active", "prefix": "", "snooze_until": 0}

def apply_rule_change(rules, key, operation, channels=None, prefix=None, minutes=None):
    if key not in DEFAULT_RULES:
        raise ValueError("Unknown rule")
    current = rules[key]
    if operation == "delete":
        rules[key] = {**default_rule(key), "status": "deleted", "channels": []}
    elif operation == "reinstall":
        rules[key] = default_rule(key)
    elif operation in {"pause", "resume", "customize", "snooze"}:
        if current["status"] == "deleted":
            raise ValueError("Reinstall the deleted rule first")
        if operation == "pause":
            current["status"] = "paused"
            current["snooze_until"] = 0
        elif operation == "resume":
            current["status"] = "active"
            current["snooze_until"] = 0
        elif operation == "snooze":
            if current["status"] != "active" or not minutes or not 1 <= minutes <= 1440:
                raise ValueError("Snooze requires an active rule and 1–1440 minutes")
            current["snooze_until"] = time.time() + minutes*60
        else:
            allowed = DEFAULT_RULES[key]["channels"]
            if channels is not None:
                if not set(channels).issubset(allowed):
                    raise ValueError("Unsupported channel for this rule")
                current["channels"] = list(dict.fromkeys(channels))
            if prefix is not None:
                if len(prefix) > 120:
                    raise ValueError("Message prefix is too long")
                current["prefix"] = prefix.strip()
    else:
        raise ValueError("Unknown operation")

class RuleBook:
    def __init__(self, hass):
        self.store = Store(hass, 1, "leak_listener_rules")
        self.rules = {key: default_rule(key) for key in DEFAULT_RULES}

    async def load(self):
        data = await self.store.async_load()
        if isinstance(data, dict):
            for key, value in data.items():
                if key in self.rules and isinstance(value, dict):
                    status = value.get("status", "active")
                    if status in {"active", "paused", "deleted"}:
                        self.rules[key]["status"] = status
                    if isinstance(value.get("channels"), list):
                        self.rules[key]["channels"] = [c for c in value["channels"] if c in DEFAULT_RULES[key]["channels"]]
                    if isinstance(value.get("snooze_until"), (int,float)):
                        self.rules[key]["snooze_until"] = value["snooze_until"]
                    if isinstance(value.get("prefix"), str):
                        self.rules[key]["prefix"] = value["prefix"][:120]

    async def change(self, key, operation, channels=None, prefix=None, minutes=None):
        candidate = deepcopy(self.rules)
        apply_rule_change(candidate, key, operation, channels, prefix, minutes)
        await self.store.async_save(candidate)
        self.rules = candidate

    def snapshot(self):
        return [{**deepcopy(value), "id": key, "available_channels": DEFAULT_RULES[key]["channels"], "snoozed": value.get("snooze_until", 0) > time.time()} for key, value in self.rules.items()]
