# Install the development candidate on Home Assistant

This repository is private and the package contains household-specific notify service IDs. Development only, **not v1.0.0**. The code has not yet been loaded or acceptance-tested on the live HA instance. Back up existing configuration before changing it; do not disable an existing leak alarm.

## Quick install — existing Leak Sensors dashboard

Recommended for the current household installation. Download [install-leak-listener.py](install-leak-listener.py) using GitHub's Download raw file button (the repository is private). Upload that single file to the HA configuration folder using Studio Code Server's file explorer (the folder containing configuration.yaml). Open the already installed **Advanced SSH & Web Terminal** app and run:

```sh
python3 /config/install-leak-listener.py
```

If your SSH app maps configuration at /homeassistant rather than /config, use that path instead. The installer bundles the five required files, preserves the existing dashboard, copies only Leak Listener files, saves previous versions in .leak-listener-backups, runs ha core check, registers or updates the single resource using the authenticated Supervisor WebSocket API, and restarts HA Core if successful. It never edits configuration.yaml, installs dependencies, exposes tokens, or writes .storage directly. Add --no-restart if you prefer to restart manually. The resource URL includes a content hash so changes load after a browser refresh.

If configuration checking fails, the installer restores previous files and does not restart. If resource registration fails after configuration validation, the files remain installed and Core is not restarted: report the error and rerun or use the manual resource registration steps below. If the restart command fails, inspect the HA logs before retrying. Installation does not establish production readiness; complete TESTING.md. This script is bundled from the current development files; future changes require regenerating it and downloading a new copy.

## Manual installation (HA Core 2026.12)
1. Download repository ZIP using GitHub **Code → Download ZIP**. Extract it.
2. Copy the complete `custom_components/leak_listener/` directory to `/config/custom_components/leak_listener/`. It contains manifest.json, __init__.py and services.yaml.
3. Copy `config/packages/leak_listener.yaml` to `/config/packages/leak_listener.yaml`. Your live configuration was verified to use `packages: !include_dir_merge_named packages/` under `homeassistant:`. Leave it intact: the supplied file already has the required outer package-name mapping. No configuration.yaml edit is necessary. On a different HA installation using !include_dir_named, remove the outer package-name key and dedent the contents by two spaces instead. Create the packages directory if needed. Do not use the automation editor for the whole package.
4. Copy `config/www/leak-listener.js` to `/config/www/leak-listener.js`.
5. In Settings → Dashboards → Resources, add `/local/leak-listener.js?v=0.1.0` as a JavaScript module. Advanced Mode may be needed. Increment query string after updates. The battery-state-card already installed in this house is optional.
6. Check configuration in Home Assistant's Tools → YAML → Check configuration. If it fails, fix before restarting. Restart HA Core (custom integration requires restart). Review system logs for leak_listener errors. Do not proceed if it fails to load.
7. Open the existing Leak Sensors dashboard (URL /leak-sensors). In edit mode, use Raw configuration editor. Back up its original YAML, then replace it with the contents of `config/dashboards/leak-listener.yaml`. Save; hard-refresh clients. Dashboard path must remain /leak-sensors or notification deep links in the package must be updated.
8. Open Overview. Expected initial discovery is six sensors L1–L6. Open Settings & History. The four mute switches should be off (meaning delivery enabled) and light flashing off. Verify both Leak Listener automations are enabled. Check the actual mobile notification and text service destinations before sending a test.
9. Complete every applicable item in TESTING.md; keep the existing physical alarms and human checks until the build is verified.

## Notify services in this installation
- `notify.mobile_app_dans_iphone_14`: critical push and incident-specific actions; confirm iOS critical alert permission and actual device delivery.
- `notify.texttodan`: backup text endpoint, not verified as SMS.
- `notify.alexa_media_echo_group_main_floor` and `notify.alexa_media_echo_bedroom`: location-specific announcements at any hour. Verify actual speakers and whether groups overlap.
- `notify.mobile_app_hassapp_salontablet`: Salon tablet push notification; keep dashboard accessible to roommate.
- HA persistent notification: always enabled.
- Optional light flashes: package uses `flash: short` on configured compatible lights only when enabled, on new incidents and unacknowledged reminders. It is not continuous flashing. No targets are configured; light flash is disabled by default. When configured, use Silence lights only on incident or turn global flashing off. The next incident remains independent. A flash already started may finish; light hardware behavior must be tested. No light is controlled by the test notification.
- No camera sirens, Mac alerts, Cottage Dash changes or water shutoff actions in this build.

## Settings, persistence and safety
The integration discovers enabled binary_sensor entities with moisture device class (state or registry) and matches battery entities via same HA device. A sensor not using the moisture device class is not discoverable until corrected; exclude nonphysical or aggregate sensors explicitly in package `exclude`. The overview's display selection uses local browser storage: new sensors display automatically unless excluded by user; it never disarms monitoring. All wet incidents and all sensor health warnings remain visible regardless of display preferences.

Default thresholds: 20% battery, 10 min unavailable grace, 5 min unacknowledged reminders, 48 h no valid device telemetry. The dashboard saves threshold changes across restarts; persisted values override YAML defaults. Missing/unavailable battery telemetry, low flag, low percentage and unavailable moisture state generate health notices. Stale telemetry uses valid same-device state reports, not a guaranteed radio heartbeat. After HA restart there is a stale-check grace period of the configured interval. Actual silent-device detection depends on ZHA/Z-Wave/etc reporting behavior; a device may retain a cached dry state. Validate this with your physical sensors and integration availability settings. The native watchdog checks the monitoring engine every five minutes; it cannot alert if HA itself or its delivery connections are down.

The integration maintains its own local storage of incidents/settings/tests and recent 100 events. Do not manually edit .storage. To avoid recording large dashboard attributes, optionally add `sensor.leak_listener_status` to existing recorder exclude entities (merge, do not overwrite); Leak Listener's own history remains independent. Removing a wet sensor does not mark the leak dry: use Retire removed sensor incident only after physical confirmation. Acknowledgment and light silence persist per incident. A new wet transition after dry opens a new incident.

## Rollback
First enable any previous protective automation. Disable the two Leak Listener automations, revert dashboard YAML, remove resource, move the package file out of packages and remove custom_components/leak_listener only after confirming the replacement monitor is in place. Check configuration and restart. Keep the repository backup. Do not remove the integration's stored incident history unless intentionally resetting it.
