# Marketplace installation — v0.7.0 development candidate

The GUI build installs all components from custom_components/leak_listener. No CLI, package YAML, JS resource registration, or manual dashboard creation.

## Publication gate

Home Assistant Marketplace (2026.11+) only installs public GitHub repositories. This master repository is private and includes historical household-specific notification configuration. **Do not make this repository public.** Publish a separate clean public repository from an explicit allowlist, after owner approval, containing custom_components/leak_listener/, hacs.json, a sanitized README, license and development tests. Do not copy legacy config/, installer, private history, installation notes, or household service names. A fresh public repository must not inherit private Git history.

## Installation after public repository is available

1. Settings → Marketplace → menu → Custom repositories → add the public repository as Integration. Connect GitHub if prompted; no private-repo access is granted.
2. Open Leak Listener in Marketplace and install. Follow any restart repair if requested. HA 2026.12 or later is required.
3. Settings → Devices & Services → Add integration → Leak Listener. Select the actual notification services from dropdowns: critical iPhone, standard tablet, backup text, Alexa announcement services. Persistent HA notifications are always enabled. Choose lights only when ready to test short flashes; default off. You can leave a channel empty and change it later through integration options.
4. Open the new **Leak Listener** sidebar panel. The integration registers and serves its own bundled panel. The previously pasted Leak Sensors dashboard is not required; leave it alone, hide it, or delete it manually after confirming the new panel works.
5. Use Settings & History to send a notification test. Confirm receipt and complete TESTING.md.

## Legacy migration

If the only previous step was pasting dashboard YAML, no cleanup is necessary. If you actually installed the old YAML package, disable/remove that package and restart before setting up the GUI integration; otherwise its notification automations might still deliver duplicate alerts. Do not run the old installer after switching to the GUI build. Persisted incident history uses the same storage key and will be reused.

## Validation and known limits

This is a development candidate, not yet a stable production release. Native HA persistent notifications and the integration event-based delivery replace the legacy YAML delivery and watchdog automations. The integration exposes the leak_listener_alert event for additional user automations; its watchdog cannot report a full Home Assistant outage or disabled integration. No water valve or Cottage Dash changes. Mobile and Alexa delivery require corresponding integrations to be working; text delivery must be tested. Notification choices are stored in the local HA config entry, not in published code. Dashboard selection remains per browser. The standalone panel uses the existing battery-state-card if registered, otherwise falls back to a native-style battery list. Verify its rendering and settings on real clients. 

## 0.3.0 changes
Use Automations to manage integration-owned rules. Pause and delete suppress that rule's configured outbound delivery, not sensor monitoring or persistent HA notices. Reinstall restores defaults; settings and photos persist across restarts. Sensor Photos accepts JPEGs produced by browser-side compression; only HA admins can change photos/rules. Authenticated HA users can view sensor photos. Use trusted HA accounts and backups. No images are sent to GitHub by the integration.

## 0.4.0 changes
The sensor selection is now shared in HA storage, defaulting to all sensors displayed on first upgrade. Browser-specific prior selections are not merged. Admins can alter the shared selection, photos, and rules; all authorized HA clients see the same saved configuration. History migrates retained events into a private local SQLite archive and supports CSV/JSON export. The archive is not subject to HA recorder retention. Acknowledgment stops per-incident reminders; snooze temporarily delays them. Rule-wide snooze affects all matching incidents and has a confirmation warning. Direct Configure link opens the integration entry; choose Configure there to edit destinations.

## 0.5.0 changes
Use Recent Events in Settings & History for the latest eight events and the separate Long-term History tab for the complete archive. Notification destinations display actual configured target names and link to integration options. Expand an active leak notification to acknowledge, snooze for the configured reminder interval, or silence lights. Ordinary notification dismissal is not acknowledgment. Marketplace creates and refreshes the update entity; check Marketplace and Settings > Updates after refresh.

## 0.6.0 changes
Marketplace refresh is normally automatic every six hours. Use each rule's Test automation control to test configured delivery, including paused rules, without creating a leak. Service acceptance is not receipt confirmation. To assign a physical button, open Settings & History → Physical alarm buttons, select a supported event entity and its press type for each action, choose a snooze duration, then save. If the button only exposes a native HA device trigger, build a native automation using action leak_listener.control_active_alarms and operation snooze or acknowledge. Only current incidents are affected; acknowledgments stop reminders without claiming the sensor is dry. The button is unassigned by default. The approved otter brand image ships in the integration brand folder.

## 0.7.0 changes
Use Marketplace → Leak Listener → three-dot menu → Update information if a new commit is not shown; then install and restart. Alarm timing is now visible in Automations and Settings & History. Default incident snooze (15 minutes on first upgrade) is separate from reminder interval and physical-button duration. Physical alarm button discovery now includes native MQTT/ZHA/Z-Wave press triggers. Existing HA automations are not inspected for conflicts or modified; this is an additional internal listener. Zigbee2MQTT may need each press type used once before it is discovered. Refresh the list. Test selected gestures during an actual marked wet/dry sensor test. For devices without a supported trigger use the native control_active_alarms action. Do not use retained MQTT action messages. A three-second subscription settling guard reduces immediate replay risk, and no future incidents are suppressed.
