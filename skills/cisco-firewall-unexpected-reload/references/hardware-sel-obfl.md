# Hardware Errors, CATERR and SEL/OBFL

## Hardware errors and exceptions

Firepower 1000/2100, Secure Firewall 1200/3100/4200 chassis, and Firepower 4100/9300 security modules.

| File | FTD native mode, expert | FTD native mode bundle | Chassis / module bundle |
|---|---|---|---|
| Machine Check Exceptions | `/opt/cisco/platform/logs/mce.log` | `dir-archives/var-common-platform_ts/opt/cisco/platform/logs/mce.log` | `/opt/cisco/platform/logs/mce.log` |
| Kernel ring buffer (platform) | `/opt/cisco/config/var/logs/dmesg.log` | `dir-archives/var-common-platform_ts/opt/cisco/config/var/logs/dmesg.log` | `/opt/cisco/config/var/logs/dmesg.log` |
| Kernel ring buffer (FTD) | `/ngfw/var/log/dmesg.log` | `dir-archives/var-log/dmesg.log` | - |
| Platform messages | `/opt/cisco/platform/logs/messages` | `dir-archives/var-common-platform_ts/opt/cisco/platform/logs/messages` | `/opt/cisco/platform/logs/messages` |

Examples:

- `mce: [Hardware Error]: Machine check events logged` (dmesg).
- `kernel: [Hardware Error]: Corrected error, no action required.` ... `DRAM ECC error` (messages).
- `mce.log`: `Hardware event. This is not a software error.`, `MCA: MEMORY CONTROLLER RD_CHANNEL0_ERR`,
  `Corrected error`, with `TIME <epoch> <date>`.

Corrected errors are corrected by the hardware; repeated or uncorrected errors around the reboot time point to
hardware. Search the Field Notices and open a TAC case with the evidence.

## CATERR on Firepower 4100/9300 security modules

A CATERR (catastrophic error) is an exception asserted by the processor: a CPU crash or a low-level problem that
makes the blade inaccessible. The chassis supervisor reboots the module.

| Evidence | Chassis (BC1) bundle path |
|---|---|
| SEL entry, for example `Processor CATERR_N #0x81 \| Predictive Failure asserted` | `*_BC1_all/CIMC<X>_TechSupport/obfl/obfl-log` (X = module ID) |
| `power cycle blade X due to CATERR` | `FPRM_A_TechSupport/var/sysmgr/sam_logs/svc_sam_dme.log`; logs before the reboot in `FPRM_A_TechSupport/opt/sam_logs.tgz` |
| Crash dump (`CRASH DUMP START TIME`, `CatErrHandler`) | `CIMC<X>_TechSupport/techsupport_pidxxxx/nv/etc/log/eng-repo/caterrlog.first` |

## SEL / OBFL (Firepower 4100/9300 security modules)

System event log (SEL) and onboard failure logs (OBFL) contain module hardware events and power status changes.
Bundle paths: `CIMC<X>_TechSupport/obfl/` and `CIMC<X>_TechSupport/var/log/sel`.

Search (case-insensitive) for `stop`, `shutdown`, `power off`, `reset`, `critical`. Examples:

| Line | Meaning |
|---|---|
| `OS stop/shutdown #0x46 \| Run-time critical stop` and `Platform Reset ISR` | OS-level stop and platform reset |
| `Host Transition Ocurred ... New state is "Power Off"` | Module powered off |
| `BMC Watchdog resetted BMC due to OOM` | The Baseboard Management Controller was reset by its watchdog (out of memory) |
