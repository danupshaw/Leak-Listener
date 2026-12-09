# Leak Listener

<img src="assets/icon.png" alt="Leak Listener otter mascot" width="128" />

**Your Home Assistant water leak monitoring and response center.**

Leak Listener brings your water leak sensors, battery health, alerts and incident history together in one place. New moisture sensors are discovered automatically, so you can spend less time maintaining dashboards and more time protecting your home.

**Current version: 1.2.2** · Home Assistant 2026.12 or later

> ⚠️ **Important:** This is an independently maintained community project provided without warranty or guaranteed support. Install and use it at your own risk. Please review the Disclaimer, Warranty, and Support section before proceeding.

## What it does

- **Monitor:** See wet/dry status, low batteries, missing sensors and stale reports.
- **Respond:** Receive configured phone, tablet, text and voice alerts; acknowledge or snooze each leak and optionally flash selected lights.
- **Maintain:** Test sensors physically, record successful tests and add location photos.
- **Customize:** Manage delivery rules, notification targets, physical alarm buttons and monitoring thresholds.
- **Review:** Browse recent events or export long-term local history.

## What's new in 1.2.2

- Clearer, more helpful instructions for sensor location photos and local storage.
- Dashboard wording focuses on everyday Home Assistant users and uses the current navigation labels.
- No changes to appearance, monitoring, alerts, or saved data.

## Visual hierarchy and collapsible alerts (1.2.1)

- Expand or collapse Notification destinations, Alarm timing and Alert automation manager independently, just like Settings.
- Clearer separation between the page, section panels and individual sensor cards in Aqua Modern and Slate Professional.
- Improved contrast across Overview, Sensors, battery rows and alert cards, while keeping the compact layout.
- Active leak count stays visible in the Alerts section heading even when collapsed.

## Interface & Mobile Experience (1.2.0)

- Mobile-friendly navigation with grouped Sensors and Settings pages.
- Aqua Modern day mode and Slate Professional night mode; automatic theme following or manual selection.
- Compact display by default, with optional Comfortable density.
- Denser battery list, smaller gauges, visible snooze status and a streamlined segmented snooze dialog.
- Separate collapsible Monitoring settings and Sensor testing sections; less empty space and improved touch controls.
- Original otter artwork, existing alarms, settings and history preserved by design.

Choose your appearance in **Settings → Appearance**. Compact is the default; appearance is saved locally for each browser/device. The existing battery snooze and critical override work as before.

## Battery warning snoozes (1.1.0)

Snooze an individual low-battery warning for a selected number of days, until charge reaches a lower percentage, or whichever happens first. Example: at 17%, snooze until 10%. The true reading stays visible, and you can edit or cancel the snooze. In Settings → Monitoring settings, configure the critical override (5% by default, 0 disables it). The override ends a snooze at or below its threshold. Leak alarms and other sensor-health warnings remain independent. Existing notifications already delivered may need manual dismissal.

## Install or update

1. Back up Home Assistant. Open **Settings → Marketplace → Custom repositories**.
2. Add `https://github.com/danupshaw/Leak-Listener` as an **Integration**, then install Leak Listener.
3. Restart if requested. In **Settings → Devices & Services**, add Leak Listener and choose your notification destinations.
4. Open **Leak Listener** from the sidebar. Check sensor discovery and perform a marked physical wet/dry test on each sensor.

For updates, open the Marketplace repository page, choose **Update information**, install the available version and restart if requested. Do not mix the old YAML installer with the integration. See [installation details](MARKETPLACE.md) and [acceptance tests](TESTING.md).

## Using the dashboard

| View | What you can do |
| --- | --- |
| Overview | Check leak protection, battery readings and battery snoozes. |
| Sensors → Sensor selection | Choose what is displayed; hiding a sensor does not disable monitoring. |
| Sensors → Sensor photos | Add or enlarge location photos. |
| Alerts | Configure, pause and test delivery rules. |
| Settings | Adjust monitoring and alarm timing, assign buttons, test sensors and see recent events. |
| Settings → Long-term history | Search and export archived events. |

## Troubleshooting and safety

If a sensor is missing, check its moisture device class, availability and enabled registry entry. If a notification is missing, verify configured targets and test the corresponding rule. For button discovery, press the desired Zigbee2MQTT gesture once and refresh. If a new release is not visible, refresh Marketplace information.

Leak Listener is supplementary protection, not a substitute for independent physical water alarms. A full Home Assistant or power outage cannot be reported by its own watchdog. A cached battery reading is not proof that a sensor is working; use physical tests and keep spare batteries. No automatic water shutoff is included.

[Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Testing guide](TESTING.md) · [Report an issue](https://github.com/danupshaw/Leak-Listener/issues)

[Outline mascot](assets/icon-outline.png) · [Retro mascot](assets/icon-retro.png)

## Marketplace update notes

For a Marketplace update, open **Settings → Updates** in Home Assistant and select the pending update. The release summary gives the new version, what changed, and any steps you need to take. Each future Marketplace release will include the same versioned summary in this README.

## ⚠️ Disclaimer, Warranty, and Support

This project is independently developed and maintained on a voluntary basis. It is made available to the community in the hope that others will find it useful.

### No Warranty

This software is provided **"as is" and "as available," without warranty of any kind, either express or implied.** No guarantees are made regarding its functionality, reliability, stability, security, compatibility, performance, or continued development.

Installation and use of this software are entirely at your own risk.

### User Responsibility

By choosing to install or use this software, you assume responsibility for maintaining, troubleshooting, and recovering your own Home Assistant installation.

Users are strongly encouraged to maintain current backups before installing, updating, or modifying this software.

To the fullest extent permitted by applicable law, the developer assumes no responsibility or liability for data loss, system instability, configuration changes, service interruptions, incompatibilities, or other damages resulting from the installation, use, update, or removal of this software.

### Support and Bug Reporting

Bug reports, feature requests, constructive feedback, and community contributions are welcomed and encouraged. Please submit these through the repository's GitHub Issues section.

While I genuinely want to help users resolve problems and improve the software, my availability to provide support is limited by my professional and personal commitments.

Support is provided on a voluntary, best-effort basis. No guarantee is made regarding:

- Responses to reported issues or support requests.
- Timelines for investigating or resolving problems.
- Availability of bug fixes or software updates.
- Compatibility with future Home Assistant releases.
- Continued maintenance or development.
- The ability to repair or restore affected Home Assistant installations.

Users should be prepared to independently troubleshoot and resolve problems that may arise.

I appreciate your understanding, patience, and willingness to contribute to making this project better for everyone.

— Dan Upshaw
