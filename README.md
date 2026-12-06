# Leak Listener

<img src="assets/icon.png" alt="Leak Listener otter mascot" width="128" />

[Outline icon](assets/icon-outline.png) · [Retro icon](assets/icon-retro.png)

A water-leak monitoring dashboard and automation for Home Assistant that automatically adapts to changes in the sensor inventory.

**Current release: v1.0.0 — owner-accepted major release.** Complete installation-specific acceptance tests before relying on the monitor; keep independent physical leak alarms in place.

## Features

- Automatically discovers enabled moisture-class binary sensors and their same-device battery sensors.
- Responsive dashboard with overview, sensor selection, sensor photos, automation manager, and settings/history.
- Display selection is shared across HA users and devices; it never disables protection. Newly added sensors appear by default.
- Per-incident reminders, acknowledgment, snooze, and independent light silence; dry notification and duration.
- Restart reconciliation; low battery, offline, missing battery, stale telemetry and removed coverage warnings.
- Physical sensor tests with stored pass times, plus a clearly marked notification test.
- Local history, configurable thresholds and independent native monitoring watchdog.
- GUI notification setup: critical iPhone push, backup text, persistent notification, Alexa and tablet; optional flash disabled pending target selection.

## New in 1.0.0

Promotes the polished 0.7.3 build without functional changes. Recent events stacks below Alarm timing, and timing fields stay next to their labels.

## New in 0.7.2

Restore all three approved otter designs as full-color 724 × 724 RGBA PNGs with transparent corners. The integration icon and repository icon use identical original-quality bytes. Preserve these assets at full resolution; do not quantize, downsample, or replace with thumbnails.

## New in 0.7.1

Removed the remaining light-colored edge pixels around the official blue otter icon, preserving the original mascot and interior highlights. Updated the bundled integration and repository icons and versioned panel asset URL.

## New in 0.7.0

Transparent otter icon corners, compact spaced controls, dedicated Alarm timing cards in Automations and Settings & History, configurable default incident snooze, and expanded physical-button selection for native MQTT/ZHA/Z-Wave press triggers and event entities. Existing automations remain unchanged; button assignments are additional internal listeners. Press a Zigbee2MQTT action once and refresh the button list if discovery has not exposed it yet. To retrieve a new commit promptly, use Marketplace → repository page → three-dot menu → Update information.

## New in 0.6.0

Official blue otter integration icon and dashboard header; outline and retro artwork retained. Each automation has a labeled timed-pause control and an individual delivery test with service-level results. Physical alarm buttons in Settings & History can bind a supported event entity and press type to snooze or acknowledge existing incidents. For Zigbee devices using native HA device triggers, use the `leak_listener.control_active_alarms` action. No physical button is assigned by default. The native Marketplace checks its catalog every six hours; no duplicate update entity is needed.

## New in 0.5.0

Colored automation icons, a notification-destinations card showing actual configured targets, separate recent and long-term event views, and clearer actionable mobile notifications. Acknowledge and snooze live incidents from Overview, Automations, or expanded companion-app notifications. Marketplace owns the update entity; no duplicate updater is needed.

## New in 0.4.0

Compact photo thumbnails and an accessible lightbox, a responsive automation grid with larger icons and titles, per-incident and per-rule timed snooze, direct integration configuration link, shared sensor display selections across all users and devices, and a persistent local SQLite event archive with CSV/JSON export. Existing recent history is migrated without duplication; older events already discarded by 0.3.0 cannot be recovered by this migration.

## New in 0.3.0

Friendly notification service labels, an editable built-in automation manager, and local location photos. Pause/resume, delete/reinstall and customize each delivery rule without disabling the sensor monitor. The manager controls integration-owned rules, not separate native HA automation entities. Persistent HA safety notices remain enabled. Use the `leak_listener_alert` event to add native HA automations independently. Photos are compressed on the client, stored in private HA storage and fetched through authenticated WebSocket; admin users can upload/replace/delete them.

## Start here

Preferred path: [Marketplace GUI installation](MARKETPLACE.md). The private master repository requires a separately approved clean public publication before Marketplace can install it. The legacy v0.1.0 [single-file installer](install-leak-listener.py) and [INSTALL.md](INSTALL.md) are retained for reference; do not mix the legacy and GUI installations. Complete [TESTING.md](TESTING.md) before relying on the monitor. See [ROADMAP.md](ROADMAP.md) and [CHANGELOG.md](CHANGELOG.md).

## Repository layout

| Path | Purpose |
| --- | --- |
| `custom_components/leak_listener/` | Local discovery, incident logic, service handlers and durable storage |
| `config/packages/leak_listener.yaml` | Household delivery and watchdog automations and helper toggles |
| `config/dashboards/leak-listener.yaml` | Lovelace dashboard |
| `config/www/leak-listener.js` | Dynamic dashboard card |
| `tests/` | Isolated incident logic tests |

No external cloud API is required for the local monitoring engine; iPhone push, Alexa and backup text may rely on external delivery services. A complete HA/power/network failure cannot be reported by the HA-based watchdog. Actual sensor availability and telemetry depend on device integrations. No automatic water shutoff or Cottage Dash change is included.

Public-release preparation: keep household-specific notification targets separate from the reusable integration and card. This private development repository currently includes household notify service IDs, so remove or replace those before making it public.
