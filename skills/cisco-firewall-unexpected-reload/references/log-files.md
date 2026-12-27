# Log Files for Reboot Analysis

Always check the rotated files too (`messages.1`, `ssp-pm.log.1`, `portmgr.out.1`, ...). Compare timestamps in the
same time zone.

## FTD `messages`

Shutdown, reboot and start logs of the FTD application (virtual, 1000/2100/1200/3100/4200, 4100/9300 modules).

| Where | Path |
|---|---|
| FTD expert mode | `/ngfw/var/log/messages` |
| FTD bundle | `dir-archives/var-log/messages` |

Search for `Defense` (`grep -a Defense /ngfw/var/log/messages`; `-a` treats binary-looking data as text). A
**graceful** shutdown shows:

```
... K01sensor:CLI Stop [INFO] Stopping Cisco Secure Firewall 1220CX Threat Defense
... K69audit-startup-shutdown:stop [INFO] Cisco Secure Firewall 1220CX Threat Defense is shutting down
... S11audit-startup-shutdown:start [INFO] Cisco Secure Firewall 1220CX Threat Defense has started
```

(Older platforms: `Stopping Cisco Firepower ...`.) A start (`has started`) without a preceding `is shutting down`
suggests an **ungraceful** reboot.

## Platform (security module / chassis) `messages`

OS kernel logs (1000/2100/1200/3100/4200 chassis, 4100/9300 modules).

| Where | Path |
|---|---|
| FTD native mode, expert | `/opt/cisco/platform/logs/messages` |
| FTD native mode bundle | `dir-archives/opt-cisco-platform-logs/messages` |
| Chassis bundle (1000/2100/1200/3100/4200), 4100/9300 module bundle | `/opt/cisco/platform/logs/messages` |

- `syslog-ng shutting down` = graceful shutdown; `syslog-ng starting up` and `kernel: ... Linux version` = boot.
- During boot, logs are written in **UTC** until the configured time zone is applied (`ssp_tz ... notify TZ to ASA
  LINA`). The same file can contain timestamps in different time zones.

## `ssp-pm.log`

ASA/FTD application shutdown or reboot (1000/2100/1200/3100/4200 chassis, 4100/9300 modules).

| Where | Path |
|---|---|
| FTD native mode, expert | `/opt/cisco/platform/logs/ssp-pm.log` |
| FTD native mode bundle | `dir-archives/opt-cisco-platform-logs/ssp-pm.log` |
| Chassis bundle (1000/2100/1200/3100/4200) | `/opt/cisco/platform/logs/ssp-pm.log` |

Graceful shutdown: `SHUTDOWN WARNING: Beginning System Shutdown request for CSP Apps` at the reboot time.

## `ssp-shutdown.log`

Written when the chassis or the security module shuts down or reboots. It contains a **process tree**
(`ps -ef --forest`) that shows **who** requested the shutdown.

| Where | Path |
|---|---|
| FTD native mode, expert | `/opt/cisco/platform/logs/ssp-shutdown.log` |
| FTD native mode bundle | `dir-archives/opt-cisco-platform-logs/ssp-shutdown.log` |
| Chassis bundle (1000/2100/1200/3100/4200), 4100/9300 module bundle | `opt/cisco/platform/logs/ssp-shutdown.log` |

1. Find `FXOS shutdown started` at the reboot time, for example
   `#### Wed Jul 23 12:56:42 UTC 2025: FXOS shutdown started: pid = 61677 cmdline = /bin/sh/sbin/fxos_log_shutdown`.
2. In the tree, find the line with `/sbin/shutdown` (or `reboot.sh`, `fxos_log_shutdown`) and read its **parent**
   processes (the lines above it, less indented):

| Parent process in the tree | Trigger |
|---|---|
| `exec_perl.pl <UUID> <IP> ... SF::System::Privileged::RebootSystem` → `reboot.sh` | Reboot requested by the manager with that UUID/IP (check with `show managers`) |
| `kp_reboot.sh Reboot requested for Software Upgrade` → `sam_reboot.sh` | Software upgrade |
| `sshd: admin` → `clish` → `sfcli.pl reboot system` → `reboot.sh` | `reboot` command in CLISH by that user |
| `acpid` → `acpi_handler.sh button/power PBTN` → `shutdown -h now` | Physical power button pressed |
| `npu_accel_mgr` → `shutdown -r now` | Requested by the NPU accelerator manager (see other platform logs) |
| `poshd` → `shutdown -h -P now` | Graceful shutdown for a power issue (power button or external power) |
| `consoled ... lina_monitor` → `shutdown -r now` | LINA state change: `reload` in the ASA/diagnostic CLI, LINA traceback (without Data plane quick reload), or incomplete synchronization from active to standby |

## `ASAconsole.log`

LINA engine console logs (virtual, 1000/2100/1200/3100/4200, 4100/9300 modules).

| Where | Path |
|---|---|
| FTD expert mode | `/ngfw/var/log/ASAconsole.log` |
| FTD bundle | `dir-archives/var-log/ASAconsole.log` |
| 4100/9300 module bundle, 1000/2100/1200/3100/4200 chassis bundle | `/opt/platform/logs/ASAConsole.log` |

- Traceback: `!! !! First Crash in tid: ... signo: 11`, `Writing live core file to flash. Please do not reload.`,
  `Coredump starting....`, `Corehelper: /opt/cisco/csp/cores/core.lina...`.
- LINA boot: `POST started...`, `Cisco Adaptive Security Appliance Software Version ...`, often after a **gap** in
  the timestamps.

## Other platform logs

Logs of platform components (1000/2100/1200/3100/4200 chassis, 4100/9300 modules) in `/opt/cisco/platform/logs/`
(FTD native mode bundle: `dir-archives/var-common-platform_ts/opt/cisco/platform/logs/`).

Search for reboot keywords (best effort; many matches are not related):

```
grep -Ei "power|reboot|reload|restart|shut" *
```

- `-E`: extended regular expression (`|` = or). `-i`: case-insensitive. `*`: all files in the folder.

Example: `npu_accel_mgr.log: ... NPU ACCEL MGR: FATAL - NPU Accelerator FAILED - REBOOTING the device !!` - the
Network Processing Unit accelerator of the Secure Firewall 4200 failed and rebooted the device.
