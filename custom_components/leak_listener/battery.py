"""Pure battery warning and snooze policy (no Home Assistant dependency)."""
def evaluate(row, config, previous, snooze, now):
    """Return next warning state, next snooze, and optional notification reason."""
    values = [b["value"] for b in row["batteries"] if b["value"] is not None]
    lowest = min(values, default=None)
    threshold = config["battery_threshold"]
    critical_at = config.get("critical_battery_threshold", 5)
    critical = bool(critical_at and lowest is not None and lowest <= critical_at)
    low = row["low_flag"] or (lowest is not None and lowest < threshold) or critical
    recovered = (bool(values) and len(values) == len(row["batteries"])
                 and not row["low_flag"] and not low)
    snooze = dict(snooze) if snooze else None
    ended = False
    if snooze:
        ended = (critical or (snooze.get("until") is not None and now >= snooze["until"])
                 or (snooze.get("level") is not None and lowest is not None and lowest <= snooze["level"]))
        if ended or recovered:
            snooze = None
    if not low:
        if recovered:
            return None, snooze, "recovered" if previous and previous.get("last_alert") else None
        # Unknown charge is not evidence of replacement or recovery.
        if ended and previous:
            previous = {**previous, "last_alert": 0}
        return previous, snooze, None
    state = dict(previous or {"last_alert": 0, "critical": False})
    if not critical:
        state["critical"] = False
    if snooze:
        return state, snooze, None
    if ended or (critical and not state.get("critical")) or not state["last_alert"] or now-state["last_alert"] >= 86400:
        state = {"last_alert": now, "critical": critical}
        return state, None, "critical" if critical else "low"
    return state, None, None

def make_snooze(row, config, now, minutes=None, level=None):
    values = [b["value"] for b in row["batteries"] if b["value"] is not None]
    lowest = min(values, default=None)
    critical = config.get("critical_battery_threshold", 5)
    if critical and lowest is not None and lowest <= critical:
        raise ValueError("Battery is at the critical override threshold")
    if not row["low_flag"] and (lowest is None or lowest >= config["battery_threshold"]):
        raise ValueError("Sensor does not currently report low battery")
    if minutes is None and level is None:
        raise ValueError("Choose a duration or battery percentage")
    if level is not None and (lowest is None or level >= lowest):
        raise ValueError("Choose a percentage below the current battery reading")
    return {"until": now + minutes*60 if minutes is not None else None, "level": level}
