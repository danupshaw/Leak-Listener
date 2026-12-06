# Acceptance testing before v1.0.0

Record date, sensor, expected result, actual result and pass/fail. A sent notification is not proof of received delivery. Do not wet the sensor electronics; briefly bridge the sensing contacts with a damp cloth according to the manufacturer, then dry them. Avoid testing on energized or hazardous equipment.

| Check | Expected |
|---|---|
| HA Check configuration and restart | No errors, both automations enabled, status sensor exists |
| Initial discovery | Six current moisture sensors and six batteries, Dishwasher ~13.5% at baseline |
| Overview and selection | Hide a dry sensor, active and health warning still appear regardless; Select all restores display; new sensor displayed automatically |
| Test notification | iPhone critical alert actually sounds with Silent/Focus enabled, backup text arrives, persistent HA notice, Salon tablet receives push, Alexa announces on intended devices |
| Physical test L1 through L6 individually | Wet incident opens, location-specific alert arrives, sensor dry closes incident, last passed timestamp updates |
| Two simultaneous sensors | Separate incident IDs and reminders; acknowledgment of one doesn't affect other |
| Acknowledge | Only chosen incident's reminders stop; stays visibly wet |
| Snooze | Reminders resume after configured interval |
| Silence lights only | No future flashes for chosen incident; other notifications continue; test only after selecting compatible lights |
| Repeat interval | Unacknowledged active incident repeats near five minutes; dry stops repeats |
| Dry confirmation | Resolution notification, duration, persistent warning replaced |
| Sensor unavailable during leak | Incident stays open and reminds; no false dry notification |
| Restart while wet | Unacknowledged existing incident re-alerts after HA starts, acknowledgment/snooze state retained as designed (startup re-alert overrides snooze for wet unacknowledged sensor) |
| Startup with previously unseen wet sensor | New incident detected without requiring transition |
| Battery alert | Dishwasher low percentage causes health warning even if manufacturer's low flag is off |
| Offline detection | Safely disconnect one test sensor and verify HA unavailable or missing telemetry behavior; restore battery and confirm health clears |
| Stale detection | Validate actual device report cadence, temporarily use a reasonable shorter stale threshold in controlled test, restore 48 h or agreed threshold |
| Add/remove | Pair/enable a test moisture sensor without editing package or dashboard; verify discovered automatically and alerts; remove/disable and verify coverage warning |
| Removed wet incident | Keep warning until manually retired after verifying safe |
| Engine watchdog | Simulate missing status only in a test instance; watchdog alerts while HA is running |
| UI | iPhone and Salon tablet render, controls accessible, no unexpected device actions |
| Optional lights | Only after explicit target selection, test short flash, no change to unrelated lights; verify global disable and remote per-incident silence |
| Logs | No exceptions, repeated writes, or widespread event subscriptions |

## Development tests
From repository root: `python -m unittest discover -s tests -v`, `python -m compileall -q custom_components tests`, and `node --check config/www/leak-listener.js`. The incident tests isolate the actual Python methods using AST; they do not establish Home Assistant integration compatibility or real notification delivery.

## 0.3.0 acceptance additions
- Confirm setup/options selectors show actual friendly labels (or readable fallback) and retain correct service IDs.
- Pause and resume individual rules, delete and reinstall, customize routing and prefix, verify delivery after restart. Persistent HA notices must continue and other rules remain active.
- Verify rule controls and photo uploads require an administrator; non-admin can view thumbnails. Upload, replace, enlarge and remove photos on phone/tablet; restart and verify persistence. Ensure images do not enter recorder state attributes.
- Confirm a new or renamed sensor appears, and a renamed registry-backed sensor retains its photo.
- Verify the new panel asset loads on upgrade and that the last sensor update timestamp and stale warning are understandable.

## 0.4.0 acceptance additions
- Photos: compact thumbnails, X remains visible, outside click and Escape dismiss the image on both Overview and Sensor Photos; test on iPhone/tablet/desktop.
- Automations: multi-column grid on desktop, single column on narrow screens, icons and larger headings. Confirm integration link opens the correct entry and Configure opens the destinations form.
- Wet test: acknowledge from Overview/Automations/mobile action, verify repeat alerts stop while wet incident remains visible; select a snooze duration, confirm expiry, resume manually, verify other incident unaffected. Test rule snooze, expiry, and restart persistence independently. A globally snoozed new-leak rule can suppress outbound notifications for new incidents; persistent HA notices remain active.
- Change sensor display selection on one admin client and observe another user/device update; verify newly added sensors appear, hidden sensors still monitor, and preferences persist after restart.
- Verify archive migration from prior retained history, new event storage across restart, filtering, load more, CSV and JSON download, and correct counts. Verify archive failure leaves recent events visible. History uses local SQLite and retains events until manually managed; include HA configuration backup. Old events discarded before upgrade cannot be restored by migration.

## 0.5.0 acceptance additions
- Compare the notification-destinations card on Automations and Settings against the design: four icon rows, configured target names, one full-width Configure link, no stray heading lines. Check after changing options.
- Verify each rule icon color; Recent Events displays at most eight records and Long-term History opens the full archive/export separately.
- Expand a real marked test incident on iOS and Android; verify acknowledge, snooze and silence lights are available, and tapping the notification body opens Leak Listener. Acknowledgment must stop repeats only for that incident. Ordinary notification dismissal is not acknowledgment.
- Confirm Marketplace's own update entity becomes on after the repository refresh and the update appears under Settings > Updates; do not add a duplicate update entity.

## 0.6.0 acceptance additions
- Confirm otter brand icon in Devices & Services and dashboard header. Verify the versioned image loads on actual HA clients. Outline/retro alternatives remain in repository assets.
- Open the timed pause disclosure, select duration, confirm external rule delivery pauses and resumes; no effect on reminder cadence or other rules. Test one automation at a time; verify labels, destination service results, receipt on actual devices, and no new leak incident. Test paused rule explicitly; deleted rule must be reinstalled. Optional flash only with confirmation. Tests do not use critical sound or exercise physical detection.
- In Settings & History assign a spare supported event button, single/short press to snooze and a different press to acknowledge. Confirm no action when dry, duplicate binding rejected, real wet test snoozed and acknowledged correctly, unrelated/new incidents unaffected, no restored-state trigger after restart. For a Zigbee2MQTT device exposing only device triggers, use a native automation with leak_listener.control_active_alarms. Verify assigned button does not also trigger unrelated actions.

## 0.7.0 acceptance additions
- Verify transparent icon corners against dark and light themes; header and Marketplace use updated asset.
- Inspect timed pause and physical button selectors on small screen and desktop; labels and controls have gaps and do not overflow.
- Set reminder interval and default incident snooze independently; verify persistence after restart and that mobile button label and actual snooze agree. Verify a custom duration outside common presets appears in the incident dropdown. Dry overview explains where controls will appear.
- Verify native MQTT device press discovery on IKEA/other Zigbee2MQTT remotes; press a missing gesture and refresh. Select an unused gesture, verify binding succeeds, test snooze/ack during a marked incident, and verify other existing HA automations remain unchanged. Check no startup/replay action; only current incidents affected. Event-entity assignments remain supported. Verify same exact press cannot be assigned to both actions; removing binding detaches listener. Inspect logs and binding errors after restart.
