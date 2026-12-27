# Checks per Platform and Scope

From the troubleshooting steps of
[Troubleshoot Unexpected Secure Firewall and Firepower Reboot](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/217663-troubleshoot-asa-or-ftd-unexpected-reloa.html).
"Crash data" = the steps in [crash-data.md](crash-data.md).

## The chassis rebooted

| Platform | Checks, in order |
|---|---|
| Firepower 1000/2100, Secure Firewall 1200/3100/4200, FTD native mode or ASA | FTD `messages` (FTD only) → `ssp-pm.log` → `ssp-shutdown.log` → `ASAconsole.log` → crash data → reset reasons (`portmgr.out`) → hardware errors → other platform logs |
| Secure Firewall 3100/4200, FTD container (multi-instance) mode | `ssp-pm.log` → `ssp-shutdown.log` → crash data → reset reasons (`portmgr.out`) → hardware errors → other platform logs |
| Firepower 4100/9300 | reset reasons (`show system reset-reason`) → crash data |
| Virtual platforms, FTD | FTD `messages` → `ASAconsole.log` → crash data |

Then:

- Reset reasons `PowerOn`, `PowerCycleRequest`, `Reset due to bad voltage`, or `No time` / `Reason: Unknown`:
  go to [power.md](power.md).
- Recurring chassis reboots: collect the **console** logs.

## The Firepower 4100/9300 security module rebooted

| Application | Checks, in order |
|---|---|
| FTD native mode or ASA | FTD `messages` (FTD only) → `ssp-pm.log` → `ssp-shutdown.log` → `ASAconsole.log` → crash data → hardware errors → SEL/OBFL → other platform logs |
| FTD container (multi-instance) mode | `ssp-pm.log` → `ssp-shutdown.log` → crash data → hardware errors → SEL/OBFL → other platform logs |

## Only a multi-instance FTD rebooted (4100/9300, 3100/4200)

FTD `messages` → `ssp-pm.log` → `ssp-shutdown.log` → `ASAconsole.log` → crash data.

## Where each check is described

| Check | Reference |
|---|---|
| FTD `messages`, platform `messages`, `ssp-pm.log`, `ssp-shutdown.log`, `ASAconsole.log`, other platform logs | [log-files.md](log-files.md) |
| Reset reasons | [reset-reasons.md](reset-reasons.md) |
| Hardware errors, SEL/OBFL | [hardware-sel-obfl.md](hardware-sel-obfl.md) |
| Power | [power.md](power.md) |
| Crash data | [crash-data.md](crash-data.md) |
