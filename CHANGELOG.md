# Changelog

## 1.2.2 — User-facing wording polish
- Clearer, more helpful instructions for sensor location photos and local storage.
- Dashboard wording focuses on everyday Home Assistant users and uses the current navigation labels.
- No changes to appearance, monitoring, alerts, or saved data.

## 1.2.1 — Visual hierarchy and collapsible alerts
- Expand or collapse Notification destinations, Alarm timing and Alert automation manager independently, just like Settings.
- Clearer separation between the page, section panels and individual sensor cards in Aqua Modern and Slate Professional.
- Improved contrast across Overview, Sensors, battery rows and alert cards, while keeping the compact layout.
- Active leak count stays visible in the Alerts section heading even when collapsed.

## 1.2.0 — Interface & Mobile Experience
- Mobile-friendly navigation with grouped Sensors and Settings pages.
- Aqua Modern day mode and Slate Professional night mode; automatic theme following or manual selection.
- Compact display by default, with optional Comfortable density.
- Denser battery list, smaller gauges, visible snooze status and a streamlined segmented snooze dialog.
- Separate collapsible Monitoring settings and Sensor testing sections; less empty space and improved touch controls.
- Original otter artwork, existing alarms, settings and history preserved by design.

## 1.1.0 — battery warning controls and documentation
- Per-sensor persistent battery warning snoozes: time, level, or first of either.
- Configurable critical battery override (default 5%; 0 disables it).
- Independent battery and other health notification tracking, while preserving existing leak incident handling.
- Native battery list with snooze controls and clear status; original icons unchanged.
- Simplified user-facing README; preserved warranty and support disclaimer.

## 1.0.0 — first major release
- Owner accepts the polished 0.7.3 build for major release; no functional changes.
- Update Marketplace manifest and versioned frontend cache path.
- Preserve existing settings, monitoring, alarm delivery, history, and original artwork. Installation-specific acceptance checks remain recommended.

## 0.7.3 — dashboard layout polish
- Stack Recent events directly below Alarm timing in an independent responsive column.
- Keep alarm timing numeric inputs next to their labels on wide screens, wrapping when necessary.
- Invalidate the bundled panel cache; preserve original artwork and all alarm behavior.

## 0.7.2 — original-quality artwork restoration
- Replace reduced-resolution/quantized artwork with all three approved 724 × 724 full-color RGBA PNGs.
- Verify exact source Git blob hashes before publication; use identical blue icon bytes for repository and bundled integration branding.
- Remove obsolete low-resolution WebP alternatives, update README links, and invalidate the panel image cache.
- No changes to monitoring, notifications, automation rules, or saved settings.

## 0.7.1 — icon correction
- Remove the remaining pale outer-edge pixels using an edge-connected transparency mask; preserve the original mascot and interior highlights.
- Update both official icon copies and versioned dashboard asset URL.
- No changes to monitoring, notification or button logic.

## 0.7.0 — development candidate
- Transparent corners on the existing official blue otter icon; preserve mascot and interior highlights.
- Smaller input padding and explicit gaps for timed rule pauses and button selection.
- Dedicated Alarm timing card: reminder interval and separate default incident snooze (15 minutes initially), used by mobile and dashboard incident controls; physical-button duration remains independent.
- Discover native device press triggers (MQTT/ZHA/Z-Wave) alongside event entities. Existing assignments persist; no separate automation is created or changed. Show binding errors and refresh discovery from the dashboard. Native listener ignores immediate subscription replay during a three-second settling period; test actual button behavior.
- Document Marketplace Update information workflow.

## 0.6.0 — development candidate
- Official blue otter integration brand icon and dashboard header; alternate outline and retro icons preserved in assets.
- Explicit timed-pause description and duration; separate from per-incident snooze and reminder interval.
- Test individual automation delivery routes with labeled notifications and service-call outcomes. Manual tests can run paused rules, never create real incidents, and flash lights only after explicit confirmation.
- Optional physical alarm button settings: separate event-entity press bindings, configurable snooze duration, and a native HA action for other Zigbee device triggers. Only incidents active at press time are affected.
- Added isolated tests for delivery and incident scope; live testing pending.

## 0.5.0 — development candidate
- Individually colored automation icons matching the design preview.
- Notification destinations card with icons, actual configured friendly names, a full-width configuration link, and no duplicate raw heading or wrapper.
- Separate recent events summary and Long-term History navigation tab.
- Prioritize acknowledgment, snooze duration and light silence in three mobile actions (Android limit); tap notification body to open the panel and expand for actions.
- Document future Cottage Dash and HomeStar incident controls; no changes to either project in this release.

## 0.4.0 — development candidate
- Compact photo gallery and image modal with top close button, backdrop click and Escape.
- Responsive automation cards with larger names and icons; active incident controls on Overview and Automations.
- Incident acknowledgment, configurable snooze duration, resume, and timed delivery-rule snooze; underlying monitoring and HA persistent safety notices remain active.
- Direct link to the specific integration entry for delivery destination and light configuration.
- Shared server-side sensor display preferences; admin changes apply across devices and users.
- Local SQLite event archive without automatic expiry, recent-history migration, paginated browsing and full CSV/JSON export.
- Fix per-sensor availability evaluation using the current sensor's state during each scan.
- Updated automated tests; live acceptance pending.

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
