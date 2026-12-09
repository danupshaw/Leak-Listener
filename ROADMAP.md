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

## 1.1.0 — delivered: distribution, documentation and battery warning controls
- [x] Replace Marketplace's commit-hash version labels with actual semantic release versions matching the integration manifest (for example, 1.1.0). Investigate tagged GitHub releases and Marketplace's release selection/update behavior; publish matching tags/releases, preserve the existing installation and upgrade path, and verify installed and available version labels in the live Marketplace.
- [x] Rewrite README.md for ordinary Home Assistant users: clear introduction, benefits, feature overview, screenshots where available, concise GUI installation and upgrade instructions, configuration examples, safety limitations, troubleshooting and links to detailed documentation. Retain official original-quality otter artwork, use readable headings and spacing, and distinguish current features from historical changes.
- [x] Correct stale repository visibility and publication instructions after checking the actual distribution configuration; review legacy documentation for consistency.

- [x] Implement per-sensor low-battery warning snoozes: a user-selected duration, a user-selected lower battery percentage (for example, snooze a warning at 17% until 10% or less), or whichever of time and percentage occurs first. Keep the measured battery level and low-battery status visible, show the active snooze and allow editing/canceling it. Persist snoozes across restarts; clear on verified battery recovery/replacement and resume warnings on expiration or threshold crossing if still low. Never suppress leak alarms, offline, stale-report, or other sensor failure alerts. Configurable critical battery override approved (default 5%, 0 disables). Test independent sensor snoozes, equality and skipped threshold readings, unavailable battery readings, restart, expiry, and battery recovery; avoid duplicate notifications.

Semantic version labels were verified on the live 1.2.1 update and installed version. Installation-specific safety testing and documentation screenshots remain open.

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

## 1.2.2 — User-facing wording polish
- [x] Remove unnecessary source-hosting references from the dashboard; explain local photo storage in ordinary user language.
- [x] Align dashboard instructions with the current navigation.
- [x] Retain both approved themes, compact default, collapsible sections, icons and monitoring behavior.
- [ ] Verify the installed dashboard wording and preservation of saved settings/history.

## Remaining validation and maintenance
- [ ] Complete installation-specific physical sensor tests, actual notification receipt tests, offline/restart and button binding checks.
- [ ] Verify upgrade persistence of sensor photos, snoozes, history and notification rules. Verify mobile/tablet/desktop rendering and both themes.
- [ ] Add user-friendly documentation screenshots with no private installation details.
- Continue matching the Marketplace release, integration version, dashboard version and user-facing update notes; check the live update entity for each release.

## Future development — proposed sequence (not yet approved for implementation)
### 1.3.0 — Preventive maintenance
- Scheduled physical sensor tests and overdue reminders; maintenance history and sensor location notes.
- Per-sensor health thresholds and adaptive reporting intervals; identify degraded monitoring coverage.
- Optional multiple location photos; coordinate battery maintenance with Battery Buddy where useful.

### 1.4.0 — Notification intelligence
- Optional per-rule escalation and repeat settings; per-sensor delivery preferences.
- Delivery diagnostics distinguishing service acceptance from actual receipt; incident acknowledgment attribution where available.
- Optional native Home Assistant automation editing bridge.

### 1.5.0 — Home ecosystem interoperability
- Optional HomeStar 4000 and Cottage Dash alert indicators and per-incident controls.
- Optional Battery Buddy maintenance coordination, Semper Sentinel location snapshots, Siri Shortcuts and Apple Watch controls.
- Retain incident identity and never implicitly acknowledge future leaks.

### 1.6.0 — Incident history and resilience
- Incident timelines, notes, maintenance reports, response-time analytics and optional incident photos.
- Archive backup/restore and retention settings; recovery diagnostics and optional independent external heartbeat monitoring.
- Optional independent physical alarm integration and UPS awareness.

### 2.0.0 — Optional active leak mitigation
- Compatible smart water valves and flow monitoring; explicit per-sensor shutoff authorization, manual override and valve-position verification.
- Distinguish plumbing from roof/external-water incidents; default to notification-only and require safe manual restoration.

The sequence and scope are proposals for owner review, not promises or release commitments. The existing optional backlog is retained below.

## Future (optional)
- Native HA automation creation/editing bridge for users wanting the standard automation editor; current event-based custom automation extension remains available.
- Optional smart water shutoff valve with plumbing/roof classification, confirmation, manual override and valve position verification.
- Cottage Dash and HomeStar 4000 alert indicators plus per-incident acknowledge, snooze and light-silence controls (coordinate in their respective projects). Physical event buttons and native action implemented in 0.6.0; consider Siri Shortcuts, Apple Watch and authenticated voice commands; retain incident IDs and never implicitly acknowledge future leaks.
- External monitoring for HA/power/internet outage, independent leak alarms.
- Custom sensor location notes and optional multiple photos.
- Adaptive per-device reporting intervals, optional escalation and repeat settings per rule; archive backup/restore and optional retention settings.
