# Leak Listener roadmap

## Development → 1.0.0
- [x] Automatically discover enabled moisture-class binary sensors and their same-device battery entities.
- [x] Dynamic overview, display selection, battery panel, settings, history.
- [x] Incident-specific acknowledgment, snooze, and light silence; independent incidents.
- [x] Health notifications, restart reconciliation, physical wet/dry test records and monitoring-engine watchdog.
- [x] Household notification automation: iPhone, backup text, HA persistent alerts, Alexa, Salon tablet.
- [ ] Verify on HA Core 2026.12: configuration validation, restart, discovery, battery rows, dashboard rendering, all notification transports and physical tests.
- [ ] Verify unit tests and CI; correct any defects found in live acceptance testing.
- [ ] Publish first tested stable release as v1.0.0.

## Post-1.0
- Select compatible light targets, verify bounded flash behavior and remote silence; keep off until explicitly configured.
- Optional smart water shutoff valve. Classify plumbing versus roof/condensation sensors, use confirmation/interlocks, manual override, valve position verification and independent testing. Do not automatically close for roof sensors.
- Cottage Dash conditional warning link (deferred by owner).
- Optional household-wide display selection instead of per-browser preference.
- Config-flow/HACS packaging and generic notification setup wizard; keep household configuration in a private local package.
- External monitoring for HA power/internet failure; on-device alarms and redundant battery-powered audible leak sensors.
- Longer archival/export of incident and physical test history; user-selectable reminder escalation.
