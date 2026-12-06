# Leak Listener roadmap

## 0.5.0 → 1.0.0
- [x] Automatic moisture sensor and same-device battery discovery.
- [x] Incident-specific acknowledgment, snooze, light silence and restart reconciliation.
- [x] GUI Marketplace install, config flow, bundled panel and notification setup.
- [x] Sensor health monitoring, physical tests and history.
- [x] Friendly notification names, editable internal notification rules and sensor location photo gallery.
- [x] Photo viewer refinements, responsive automation layout, timed snooze, shared display preferences, long-term event archive and CSV/JSON export.
- [x] Colored rule icons, notification-destinations card, separate recent and long-term history, clearer mobile actions.
- [ ] Verify Marketplace update path, rule persistence, actual notification delivery, every physical sensor, offline/restart behavior, photo upload/enlargement on phone and tablet.
- [ ] Select compatible flash lights and verify remote light silence when owner chooses targets.
- [ ] Resolve acceptance defects and publish verified v1.0.0.

## Future (optional)
- Select final otter brand icon and bundle brand assets after approval.
- Native HA automation creation/editing bridge for users wanting the standard automation editor; current event-based custom automation extension remains available.
- Optional smart water shutoff valve with plumbing/roof classification, confirmation, manual override and valve position verification.
- Cottage Dash and HomeStar 4000 alert indicators plus per-incident acknowledge, snooze and light-silence controls (coordinate in their respective projects). Consider physical buttons, Siri Shortcuts, Apple Watch and authenticated voice commands; retain incident IDs and never implicitly acknowledge future leaks.
- External monitoring for HA/power/internet outage, independent leak alarms.
- Custom sensor location notes and optional multiple photos.
- Adaptive per-device reporting intervals, optional escalation and repeat settings per rule; archive backup/restore and optional retention settings.
