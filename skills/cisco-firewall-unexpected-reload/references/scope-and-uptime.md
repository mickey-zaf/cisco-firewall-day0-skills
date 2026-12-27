# Reboot Scope and Uptime

Goal: find what rebooted - the ASA/FTD **application**, the Firepower 4100/9300 **security module**, or the
**chassis** - by comparing uptimes.

## Application (ASA / FTD) uptime

| Where | How |
|---|---|
| ASA CLI | `show version` - line `<hostname> up <time>` |
| FTD CLISH | `show version system` - line `<hostname> up <days> <hours>` |
| FTD troubleshoot bundle | `command-outputs/usr-local-sf-bin-sfcli.pl show_tech_support asa_lina_cli_util.output`, line `<hostname> up ...` |
| ASA show tech | `show version` section |

`show version system` (FTD CLISH): `system` adds the LINA `show version` output (ASA software version, FXOS/SSP
version, uptime) to the FTD versions.

## Operating system uptime (FTD native mode)

For FTD in native mode on virtual platforms, Firepower 1000/2100 and Secure Firewall 1200/3100/4200, the chassis
uptime is about the same as the operating system uptime.

| Where | How |
|---|---|
| FTD expert mode | `uptime` - `up 6 days, 8:01` |
| FTD troubleshoot bundle | `dir-archives/var-log/top.log` - each sample starts with a date line and `top - HH:MM:SS up ...` |

## Blade uptime (multi-instance FTD on 3100/4200, ASA on 1000/2100/1200/3100/4200)

There is no command for the chassis uptime here. Check the blade uptime:

```
connect fxos
scope ssa
show slot detail expand
```

- `connect fxos`: from the FTD/ASA CLI to the FXOS CLI.
- `scope ssa`: the security services (applications) scope.
- `show slot detail expand`: slot details including `Blade Uptime: up 16 hours, 2 min`.

Chassis bundle: `opt/cisco/platform/logs/sysmgr/sam_logs/topout.log` (`top - 13:15:22 up 16:02`).

## Firepower 4100/9300

| Uptime | Where |
|---|---|
| Chassis | FXOS: `connect fxos` then `show system uptime` (`System start time`, `System uptime`, `Kernel uptime`). Bundle: `*_BC1_all/FPRM_A_TechSupport/sw_techsupportinfo` |
| Security module | FXOS: `scope ssa` then `show slot detail expand` (`Blade Uptime`). Bundle: `*_BC1_all/FPRM_A_TechSupport/sam_techsupportinfo` |
| Application | as above (`show version` / `show version system`) |

## Reading the result

- Application uptime shorter than the module/chassis uptime: only the application rebooted (for example a traceback
  on multi-instance, or a LINA restart with Data plane quick reload).
- Module uptime shorter than the chassis uptime (4100/9300): the security module rebooted.
- All uptimes about equal: the chassis rebooted (or, on 1000/2100/1200/3100/4200 native mode, the application
  reboot rebooted the chassis).
- Boot time = time of the output minus the uptime. Compare it with the incident time (same time zone).
