# Leak Listener roadmap

## 1.0.0 — delivered features
- [x] Automatic moisture sensor and same-device battery discovery.
- [x] Incident-specific acknowledgment, snooze, light silence and restart reconciliation.
- [x] GUI Marketplace install, config flow, bundled panel and notification setup.
- [x] Sensor health monitoring, physical tests and history.
- [x] Friendly notification names, editable internal notification rules and sensor location photo gallery.
- [x] Photo viewer refinements, responsive automation layout, timed snooze, shared display preferences, long-term event archive and CSV/JSON export.
- [x] Colored rule icons, notification-destinations card, separate recent and long-term history, clearer mobile actions.
- [x] Official otter branding, individual rule delivery tests, clearer timed pause, optional physical alarm button support.
- [x] Transparent icon corners, clearer alarm timing, compact control spacing, native device-trigger button selection.
- [ ] Verify Marketplace update path, rule persistence, actual notification delivery, every physical sensor, offline/restart behavior, photo upload/enlargement on phone and tablet.
- [ ] Select compatible flash lights and verify remote light silence when owner chooses targets.
- [x] Owner accepted the polished interface and authorized promotion to v1.0.0.

Outstanding installation-specific checks above remain open; the version promotion does not certify them as completed.

## 1.1.0 — next minor release: distribution, documentation and battery warning controls
- [ ] Replace Marketplace's commit-hash version labels with actual semantic release versions matching the integration manifest (for example, 1.1.0). Investigate tagged GitHub releases and Marketplace's release selection/update behavior; publish matching tags/releases, preserve the existing installation and upgrade path, and verify installed and available version labels in the live Marketplace.
- [x] Rewrite README.md for ordinary Home Assistant users: clear introduction, benefits, feature overview, screenshots where available, concise GUI installation and upgrade instructions, configuration examples, safety limitations, troubleshooting and links to detailed documentation. Retain official original-quality otter artwork, use readable headings and spacing, and distinguish current features from historical changes.
- [x] Correct stale repository visibility and publication instructions after checking the actual distribution configuration; review legacy documentation for consistency.

- [x] Implement per-sensor low-battery warning snoozes: a user-selected duration, a user-selected lower battery percentage (for example, snooze a warning at 17% until 10% or less), or whichever of time and percentage occurs first. Keep the measured battery level and low-battery status visible, show the active snooze and allow editing/canceling it. Persist snoozes across restarts; clear on verified battery recovery/replacement and resume warnings on expiration or threshold crossing if still low. Never suppress leak alarms, offline, stale-report, or other sensor failure alerts. Configurable critical battery override approved (default 5%, 0 disables). Test independent sensor snoozes, equality and skipped threshold readings, unavailable battery readings, restart, expiry, and battery recovery; avoid duplicate notifications.

Live acceptance testing, Marketplace semantic version verification, and screenshots remain open.

## 1.2.0 — Interface & Mobile Experience
- [x] Separate Testing & monitoring into independent Sensor testing and Monitoring settings cards/sections; preserve recent events placement and existing behavior.
- [x] Mobile-first responsive layout: compact navigation, sensible card widths, wrapping, accessible touch targets and no horizontal overflow; test phone, tablet and desktop.
- [x] Compress battery rows and gauges; align sensor name, actual battery percentage and warning/snooze state, with compact actions that remain accessible.
- [x] Refine battery snooze dialog: compact dropdown, aligned fields, reduced empty space, responsive sizing, accessible labels and focus.
- [x] Evaluate visual design concepts before implementation; preserve original mascot, HA theme compatibility, legible warning/critical states, settings and history.
- [x] Aqua Modern / Slate Professional appearance; follow HA or manual selection, Compact default and optional Comfortable density per device.
- [x] Publish meaningful update descriptions from the changelog for HA Settings updates.
- [ ] Verify the chosen interface on actual mobile and desktop clients, including long names, unknown battery readings and critical override states.

## 1.2.1 — Visual hierarchy and collapsible alerts
- [x] Independent collapsible Alerts sections; active incident count remains visible in the alert manager heading.
- [x] Three distinct page, section and item surfaces in both themes; stronger card borders, compact battery rows.
- [x] Preserve the approved navigation, appearance settings, button and snooze dialog styling, and all protected artwork.
- [ ] Verify visual contrast and expand/collapse behavior on actual mobile and desktop clients; confirm native update dialog and post-upgrade data.

## Future (optional)
- Native HA automation creation/editing bridge for users wanting the standard automation editor; current event-based custom automation extension remains available.
- Optional smart water shutoff valve with plumbing/roof classification, confirmation, manual override and valve position verification.
- Cottage Dash and HomeStar 4000 alert indicators plus per-incident acknowledge, snooze and light-silence controls (coordinate in their respective projects). Physical event buttons and native action implemented in 0.6.0; consider Siri Shortcuts, Apple Watch and authenticated voice commands; retain incident IDs and never implicitly acknowledge future leaks.
- External monitoring for HA/power/internet outage, independent leak alarms.
- Custom sensor location notes and optional multiple photos.
- Adaptive per-device reporting intervals, optional escalation and repeat settings per rule; archive backup/restore and optional retention settings.
