# Changelog

## 0.3.0 — development candidate
- Friendly notification labels use HA device/entity names where available, with readable fallback labels.
- Automation manager with per-rule routing, message prefix, pause/resume, delete/reinstall and reset; persistent safety notices remain active.
- Sensor photo gallery, thumbnail enlargement, replace/delete, authenticated local storage and bounded JPEG uploads.
- Rename telemetry to sensor updates and show latest reported time. Sensor reports are not guaranteed radio heartbeats.
- Tests for rules and image input; live acceptance pending.

## 0.2.0 — Marketplace development candidate, 2026-12-05
- Add hacs.json, config flow, translations and options flow.
- Bundle sidebar panel and dashboard assets inside the integration; no manual Lovelace resources.
- Local config-entry notification routing and independent interval watchdog replace the legacy package for GUI installation.
- Retain v0.1.0 manual installer and YAML for historical reference only.
- Public distribution blocked pending approval of a separate sanitized public repository; live GUI acceptance testing pending.

## 0.1.0 — development candidate, 2026-12-05
- Initial local HA integration, targeted state listeners and 30-second reconciliation.
- Automatic moisture sensor/battery discovery and independent leak/health incidents.
- Persist acknowledgments, snooze, light silence, physical test results and a 100-event history.
- Dashboard with native sections and optional battery-state-card reuse; display selection only.
- Household notification package with watchdog and default-enabled phone, backup text, Alexa and Salon tablet.
- Light flashes are disabled and target list empty; no Cottage Dash change or water shutoff action.
- No live installation or production acceptance testing yet.

## 1.0.0 — planned
Reserved for the first fully tested and verified production release.
