# Troubleshoot Bundle Analysis

## 1. Extract the bundle

Use the **Cisco Firewall Troubleshoot Bundle Extractor**:
<https://github.com/CiscoDevNet/cisco-firewall-troubleshoot-extractor>

- Supports FTD and FMC troubleshoot bundles, FXOS FPRM bundles (including ASA FPRM) and Firepower 4100/9300 BC1
  chassis bundles. Nested `.tar`, `.tar.gz`, `.tgz` and `.gz` archives are extracted recursively.
- Requires Python 3.12 or later; standard library only. The original bundle is not changed.

Run it from an empty working directory (the output is created in the **current** directory):

```
python <path>/cisco_fw_bundle_extractor.py -f "<path>/<bundle>.tar.gz"
```

- `-f` / `--file`: path to the bundle. Without `-f`, the script asks for the path.
- `--help`: all options and examples. `--version`: script version.

Output:

| Item | Content |
|---|---|
| `<bundle-name>_extracted` | All extracted contents, original directory structure. |
| `<bundle-name>_important files` | Copies of selected diagnostics (see below). For FTD/FMC, files are copied without their parent directories. |
| `failed_extractions.txt` | Errors, only when an operation fails. |

Exit code: `0` success, `1` extraction or copy failure, `2` invalid usage.

How to generate the bundles: [Troubleshoot Firepower File Generation Procedures](https://www.cisco.com/c/en/us/support/docs/security/sourcefire-defense-center/117663-technote-SourceFire-00.html).

## 2. Identify the device and the time

Read these first, in the `important files` folder:

| File | What to get |
|---|---|
| `device_info.json` (newer releases, for example 7.6) | Model, serial number, hostname, software, Snort and VDB versions. |
| `ims.conf` | Hardware and software information. |
| `patch_history_detailed` | Upgrade history with dates. A problem that started after an upgrade points to the new version. |
| `update_state.json` | Last update and device hostname. |
| `date.output`, `hwclock -r.output` | Bundle time and hardware clock. Use them to place the incident in the logs. |
| `Lina_troubleshoot` (FTD) | LINA show tech: `show version`, `show failover`, `show cluster info`, interfaces, `show crashinfo` and more. |

Confirm that the bundle was generated **after** the incident and that the logs cover the incident time. Logs
rotate (`messages`, `messages.1`, ...): check all rotated files.

## 3. Where to look first (FTD/FMC)

Descriptions are from the extractor's
[FILE_REFERENCE.md](https://github.com/CiscoDevNet/cisco-firewall-troubleshoot-extractor/blob/main/FILE_REFERENCE.md).
Availability depends on platform, version and configuration.

| Symptom | Files to check first |
|---|---|
| Policy deployment failure | `policy_deployment.log`, `action_queue.log`, `ngfwManager.log` (FTD); `usmsharedsvcs.log`, `vmssharedsvcs.log` (FMC) |
| Unexpected reboot / traceback | `ssp-shutdown.log`, `portmgr.out`, `messages`, `ASAconsole.log`, the `for CORE in ...` outputs (core files), `prune_cores.log`, `top.log` (uptime) |
| HA / failover | `fover_trace.log`, `ngfwManager.log`, `Lina_troubleshoot` (`show failover`, `show failover history`) |
| Cluster | `cluster_trace.log`, `ngfwManager.log`, `Lina_troubleshoot` (`show cluster info`, `show cluster history`) |
| CPU / memory / performance | `top.log`, `CGroups.log` (out-of-memory), `iotop.log`, `Lina_troubleshoot` |
| Disk space | `df -k.output`, `df -a.output`, the `ls -RAlsht ...` file listing, `lsof +L1 +c0.output` (deleted files still open) |
| Clock / NTP | `ntp.log`, `asa-ssp_ntp.log`, `date.output`, `hwclock -r.output` |
| Interfaces / chassis (FXOS-based platforms) | `portmgr.out`, `svc_sam_portAG.log`, `svc_sam_dme.log`, `svc_sam_appAG.log`, `topout.log` |
| Process failures | `process_stderr.log`, `process_stdout.log`, `messages` |
| Management IP / connectivity | `ifconfig -a.output` |
| FMC backup | `backup.log` |

## 4. FXOS chassis and module bundles

For FXOS FPRM and BC1 bundles, the extractor keeps the relative paths and copies the key reports and the platform
and SAM logs:

| File | Content |
|---|---|
| `tech_support_brief` | Summary of the chassis: versions, slots, applications, faults, interfaces. |
| `sam_techsupportinfo` | Detailed FXOS (SAM) configuration and state, for example `show slot detail expand`. |
| `sw_techsupportinfo` | Supervisor outputs, for example `show system uptime`, `show system reset-reason`, `show cores`. |
| `sw_kernel_trace_log` | Kernel trace, including `show logging onboard internal reset-reason`. |
| `list_of_device_cores` | Core files on the chassis. |
| `sam_logs/`, `opt/cisco/platform/logs/` | Platform and SAM logs (for example `svc_sam_dme.log`, `portmgr.out`, `ssp-pm.log`). |

On Firepower 4100/9300 BC1 bundles, each component (`FPRM_A_TechSupport`, `CIMC<X>_TechSupport`, ...) is extracted
into its own folder.

## 5. ASA show tech

The ASA `show tech-support` is a text file; the extractor is not needed. Search it for `show version` (uptime,
reload reason), `show failover`, `show crashinfo`, `show interface`, `show cpu usage`, `show memory`, `show blocks`.

## 6. How to report evidence

For each finding, give: file name, timestamp (with time zone), the exact line, and its meaning. Do not paste
sensitive data (passwords, keys, customer IP addresses) into public places.
