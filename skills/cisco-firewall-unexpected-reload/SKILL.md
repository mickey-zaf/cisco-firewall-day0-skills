---
name: cisco-firewall-unexpected-reload
description: Troubleshoot unexpected reboots, reloads and restarts of Cisco Secure Firewall and Firepower devices (FTD and ASA on Firepower 1000/2100/4100/9300, Secure Firewall 1200/3100/4200, and virtual platforms). Finds what rebooted (application, security module or chassis), when, and why - graceful vs ungraceful, user or FMC request, upgrade, software traceback (crash), hardware errors, power - from uptime, messages, ssp-pm.log, ssp-shutdown.log, portmgr.out, FXOS reset reasons, ASAconsole.log, MCE, SEL/OBFL logs and crashinfo/core files. Builds a reboot timeline from extracted troubleshoot bundles. Use when a firewall rebooted unexpectedly, keeps reloading, crashed, or a traceback/core file was found.
license: Apache-2.0
metadata:
  version: "1.0"
  repository: https://github.com/CiscoDevNet/cisco-firewall-day0-skills
  based-on: https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/217663-troubleshoot-asa-or-ftd-unexpected-reloa.html
---

# Unexpected Reboot of Secure Firewall / Firepower

Based on the public Cisco documents
[Troubleshoot Unexpected Secure Firewall and Firepower Reboot](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/217663-troubleshoot-asa-or-ftd-unexpected-reloa.html)
and
[Collect Data for Root Cause Analysis of Software Traceback/Crash in Secure Firewall](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/224669-collect-data-for-root-cause-analysis-of.html).

"Reboot", "reload" and "restart" mean the same here. An **unexpected** reboot is any reboot except software
installation or upgrade, and user-triggered actions (CLI, UI, power off/on).

This skill is a **sample baseline**: adapt and validate it for your environment.

## Guardrails

- **Data privacy**: bundles and logs contain sensitive data. Use only an AI tool approved by your organization.
- **Read-only**: only read logs and run `show`/`dir` commands. Do not reload, reimage, restart processes or delete
  files (including core files) to "fix" the problem. **Do not rename** crashinfo, core or minidump files. The only
  exception is the collection procedure in [references/crash-data.md](references/crash-data.md): it creates a
  temporary **copy** of a crash file for the upload; only that copy may be deleted, after the upload is verified.
- **Explain every command** (keywords, where to run it, good vs bad result). Do not invent commands or paths.
- **Cite evidence**: file, timestamp with time zone, exact line.
- If the `cisco-firewall-day0` skill is installed, use it for defects, Security Advisories, Field Notices and the
  TAC case draft. Otherwise, follow steps 7-8 below.

## Workflow

### 1. Timestamp and environment

- Incident timestamp, as precisely as possible, **with the time zone**. One-time or recurring?
- Hardware, software type (ASA or FTD), software version, and mode (**native** or **multi-instance** / container).
  See [Verify Firepower Software Versions](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/217884-verify-firepower-software-versions.html)
  and [Verify Firepower Mode, Instance, Availability, Scalability Configuration](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/217901-verify-firepower-mode-instance-high-av.html).
- Deployment: standalone, HA, cluster. Recent changes: upgrade, deployment, traffic, power work.

### 2. Collect the files

Troubleshoot files per platform: [Troubleshoot Firepower File Generation Procedures](https://www.cisco.com/c/en/us/support/docs/security/sourcefire-defense-center/117663-technote-SourceFire-00.html).

| Platform | Files |
|---|---|
| FTD (all platforms) | FTD troubleshoot bundle |
| Firepower 1000/2100, Secure Firewall 1200/3100/4200 | FTD bundle (native mode); chassis bundle (`show tech-support fprm detail`) for ASA or container mode |
| Firepower 4100/9300 | Chassis (BC1) bundle **and** security module bundle |
| ASA | `show tech-support` (+ chassis bundle as above) |

Extract them with the [Cisco Firewall Troubleshoot Bundle Extractor](https://github.com/CiscoDevNet/cisco-firewall-troubleshoot-extractor).
The bundle must be generated **after** the reboot.

### 3. Build the timeline

```
python scripts/reload_timeline.py "<bundle>_extracted" ["<chassis-bundle>_extracted" ...] --assume-offset +01:00
```

- Positional arguments: one or more **full extracted bundle folders** (preferred). The `important files` folder
  is a partial input: it does not contain the rotated logs and several hardware and crash files. Do not conclude
  that something did not happen only because the timeline does not show it.
- `--assume-offset`: UTC offset of the logs that have no time zone (for example `+01:00`; default UTC). Events
  are sorted and filtered in **UTC**; each event also shows the time as logged.
- `--since` / `--until`: limit to a UTC time window, for example `--since "2025-07-22 00:00"`.
- `--format`: `table` (default), `csv` or `json`.

The script lists boots, graceful shutdowns and their trigger, reset reasons, tracebacks, core files, hardware errors
and power events. It reads only the files it knows; **it does not replace** the analysis below. Check the device
time zone: platform logs are written in UTC during boot, until the configured time zone is applied.

### 4. Find the reboot scope

What rebooted: the **application** (ASA/FTD), the **security module** (4100/9300), or the **chassis**?
Compare the uptimes. See [references/scope-and-uptime.md](references/scope-and-uptime.md).

Default behavior:

- FTD native / ASA on Firepower 1000/2100, Secure Firewall 1200/3100/4200: an application reboot also reboots the
  chassis.
- FTD native / ASA on a Firepower 4100/9300 module: the security module reboots too; the chassis does not.
- FTD multi-instance (4100/9300, 3100/4200): only that instance reboots.
- A 4100/9300 module reboot reboots all its applications. A chassis reboot reboots all modules and applications.
- A LINA traceback reboots the firewall, except on versions and platforms with **Data plane quick reload**
  (ASA 9.20(x), FTD 7.4.1). A process manager (`pm`) termination reboots the firewall.

### 5. Follow the platform path

Go through the checks for the platform and scope in [references/platform-paths.md](references/platform-paths.md).
Each check is described in:

- [references/log-files.md](references/log-files.md) - FTD `messages`, platform `messages`, `ssp-pm.log`,
  `ssp-shutdown.log` (with the trigger process tree), `ASAconsole.log`, other platform logs.
- [references/reset-reasons.md](references/reset-reasons.md) - `portmgr.out` and FXOS `show system reset-reason`.
- [references/hardware-sel-obfl.md](references/hardware-sel-obfl.md) - MCE, dmesg, CATERR, SEL/OBFL.
- [references/power.md](references/power.md) - power and PSU questions and outputs.
- [references/crash-data.md](references/crash-data.md) - traceback signs, crashinfo, core and minidump files.

### 6. Conclude

Classify the reboot:

| Class | Typical evidence |
|---|---|
| Graceful, user or FMC request | `ssp-shutdown.log` tree with `sfcli.pl reboot` or `RebootSystem` from the FMC UUID/IP |
| Graceful, upgrade | `Reboot requested for Software Upgrade`, `patch_history_detailed` |
| Software traceback | `First Crash in tid`, `Coredump starting`, `crashinfo`/core files with a time that matches the incident |
| LINA state change (ambiguous) | `lina_monitor` parent in the `ssp-shutdown.log` tree. Possible causes: `reload` in the ASA/diagnostic CLI, LINA traceback, or incomplete HA synchronization. Confirm with `ASAconsole.log`, crash files, the HA history and the user's actions. |
| Hardware | MCE / `[Hardware Error]`, CATERR, NPU accelerator failure, FPGA watchdog |
| Power | `PowerOn`, `PowerCycleRequest`, bad voltage, `No time / Reason: Unknown`, power button (`PBTN`), `poshd` |
| Unknown | no graceful shutdown logs and no reset reason: collect console logs if it recurs |

### 7. Known defects

Search the [Bug Search Tool](https://bst.cloudapps.cisco.com/bugsearch) with the keywords **unexpected**,
**reboot**, **power**, **reload**, **restart**, **silent**, plus the process or traceback text. If a defect
matches, check its symptoms and conditions, apply the workaround or upgrade to a fixed release.

### 8. Engage TAC

- With signs of a software traceback, open a TAC case with the data from
  [references/crash-data.md](references/crash-data.md).
- Otherwise, open a case with the bundles, the timeline, the reboot scope and the evidence, plus console logs if the
  reboot recurs.

## Scripts

- [scripts/reload_timeline.py](scripts/reload_timeline.py) - reboot timeline from extracted bundles (Python 3.9+,
  standard library only).
