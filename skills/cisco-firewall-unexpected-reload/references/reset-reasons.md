# Reset Reasons

## Firepower 1000/2100, Secure Firewall 1200/3100/4200: `portmgr.out`

| Where | Path |
|---|---|
| FTD native mode, expert | `/opt/cisco/platform/logs/portmgr.out` |
| FTD native mode bundle | `dir-archives/opt-cisco-platform-logs/portmgr.out` |
| Chassis bundle | `/opt/cisco/platform/logs/portmgr.out` |

Find the `Last reset cause` lines at the reboot time (check `portmgr.out.1`, `portmgr.out.2`, ... too).

| Reset reason | Explanation |
|---|---|
| `PowerOn` | Power-on event (AC power cycle). |
| `LocalSoft` | Local software reset (software reset to the CPU). |
| `FanFail` | Fan-tray absence or fan failure detected; the system power-cycled. |
| `RP-Reset` | Power cycle requested by the software. |
| `BootRomUpgrade` | Image upgrade flash reset. |
| `BootRomUpgradeFail` | The upgrade process failed. |
| `Watchdog/PCH` | Watchdog timer timeout in the FPGA. |
| `Manual` | Manual push-button reset. |
| `SwitchOff` | Manual power switch toggle-off. |
| `Unrecoverable Error` | CPU catastrophic error signal. |
| `ResetRequest` | The CPU asserted the reset signal. Also caused by a kernel panic, and shown when an FTD reboot is triggered manually from CLISH, LINA or the FMC. |
| `PowerCycleRequest` | The CPU asserted a sleep signal. |

## Firepower 4100/9300: FXOS `show system reset-reason`

```
connect fxos
show system reset-reason
```

- `connect fxos`: from the FXOS CLI to the FXOS (NX-OS-like) command shell.
- `show system reset-reason`: the last reset reasons of the supervisor, newest first, for example
  `At 612806449 usecs after Tue Jul 22 23:50:33 2025 / Reason: Reset Requested by CLI command reload`.

Chassis bundle: `*_BC1_all/FPRM_A_TechSupport/sw_techsupportinfo`.

Common reasons:

- Reset requested by CLI command reload.
- The last reset was caused by watchdog timeout.
- Reset requested due to fatal system error / fatal module error.
- Power down due to a temperature sensor policy trigger.
- Reset due to bad voltage.
- Reset caused by multiple non-correctable ASIC memory errors.
- Reset due to kernel panic.
- Reset triggered due to HA policy of switchover.
- Kernel reboot request.
- Reset because of an unknown reason.

`No time` with `Reason: Unknown` usually means an abrupt **power loss** or a **PSU** problem. Check for external
power loss or PDU problems, and see [power.md](power.md).

Also check the onboard reset reason:

```
connect fxos
show logging onboard internal reset-reason | no-more
```

- `show logging onboard internal reset-reason`: OBFL software and hardware reset reasons per module, for example
  `Reset Reason (HW): FPGA reset code: 0x0001 / FPGA Power-ON Reset`.
- `| no-more`: print the whole output without paging.

Chassis bundle: `*_BC1_all/FPRM_A_TechSupport/sw_kernel_trace_log`.
