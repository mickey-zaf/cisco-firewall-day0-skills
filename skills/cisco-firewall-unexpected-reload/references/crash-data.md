# Crash (Traceback) Data

From [Collect Data for Root Cause Analysis of Software Traceback/Crash in Secure Firewall](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/224669-collect-data-for-root-cause-analysis-of.html).

**Do not rename** crashinfo, core or minidump files. Note the full path of each file.

## 1. Context

- Exact hardware, software version, ASA or FTD, native or multi-instance mode.
- Recent changes (traffic, configuration, commands) with timestamps and time zone.
- If the traceback followed specific commands: the terminal session output; on ASA with command authorization, the
  command authorization reports (for example from ISE).

## 2. Find the crash files

### ASA

| Command | Shows |
|---|---|
| `show crashinfo` | The latest crashinfo. |
| `dir` | `crashinfo_lina.<pid>.<YYYYMMDD>.<HHMMSS>` files on `disk0:`. |
| `dir coredumpfsys` | Core files, for example `core.lina.11.10335.1754311379.gz`. |
| `show coredump` | Whether the coredump feature is enabled (disabled by default on ASA virtual). |

### FTD

| Where | Files |
|---|---|
| Diagnostic CLI: `show crashinfo`, `dir` | Latest crashinfo; `crashinfo_lina.*` files on `disk0:` |
| Expert mode `/mnt/disk0/` | `crashinfo_lina.*` |
| Expert mode `/ngfw/var/data/cores/` and `/ngfw/var/common/` | `core.lina.*.gz` and other core files |
| FTD bundle | crashinfo files under `dir-archives` (search for `crashinfo_lina`); core file names in `command-outputs/for CORE in ...` |
| Snort 3: expert `/ngfw/var/log/crashinfo/`, bundle `dir-archives/var-log/crashinfo/` | `snort3-crashinfo.*` |
| Snort 3: expert `/ngfw/var/data/cores/`, bundle `file-contents/ngfw/var/data/cores/` | `minidump_*_snort3_*.dmp` |

### Firepower 4100/9300 security modules

```
connect module 1 console
support filelist
```

- `connect module 1 console`: open the console of the security module in slot 1.
- `support filelist`: browse the module directories; open `Crashinfo_and_Core_Files`.

### FXOS

- Firepower 1000/2100, Secure Firewall 1200/3100/4200: `connect local-mgmt`, then `dir workspace:/cores` and
  `dir workspace:/cores_fxos`. Chassis bundle: `opt/cisco/platform/logs/prune_cores.log`.
- Firepower 4100/9300: `connect local-mgmt`, then `dir workspace:/cores`. Chassis bundle: `show cores` output in
  `*_BC1_all/FPRM_A_TechSupport/sw_techsupportinfo`.
- `connect local-mgmt`: the FXOS local management shell. `dir workspace:/cores`: list the core files.

## 3. Are the files related to the incident?

Compare the file time with the incident time. Core and minidump names contain an **epoch** timestamp
(`core.lina.11.14993.1753342057.gz` → `1753342057`). Convert it on any Linux host with
`date -u -d @1753342057` (→ `Thu Jul 24 07:27:37 UTC 2025`): `-d @<n>` reads the number as seconds since
1970-01-01 UTC, and `-u` prints the result in UTC (without `-u`, `date` uses the time zone of the host).
`scripts/reload_timeline.py` converts these names to UTC automatically.

## 4. Collect and upload

These steps copy files; they do not change the original crash files.

- Before copying a core file, check that the destination has enough free space (core files can be hundreds of MB);
  for example `dir disk0:` in the diagnostic CLI shows the free bytes.
- ASA: `copy flash:/<file> scp:` (or `ftp:`, `tftp:`, `smb:`).
- FTD: copy the file to `/mnt/disk0/` and `copy disk0:/<file>` from the diagnostic CLI; or upload from expert
  mode; or `copy workspace:/<file>` from `connect local-mgmt` (native mode on 1000/2100/1200/3100/4200); or copy
  the file to `/ngfw/var/common/` and download it from the FMC (**Devices > File Download**). See also
  [Collection of Core Files From a Firepower Threat Defense Device](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/216245-collection-of-core-files-from-a-firepowe.html).
- Verify that the uploaded file is complete (same size as the original). Then delete only the **temporary copy**
  you created in `/mnt/disk0/` or `/ngfw/var/common/` - never the original in `/ngfw/var/data/cores/`.
- 4100/9300 module: `support diagnostic` → manual archive → add the crash files to the module show-tech.

## 5. Additional data for the TAC case

- Show-tech / troubleshoot files: ASA show tech, FTD troubleshoot, 4100/9300 module and chassis show-tech,
  1000/2100/1200/3100/4200 chassis show-tech (3100/4200 container mode: FMC > Devices > chassis > Troubleshoot
  Files).
- FTD: FMC **Health Monitor** screenshots covering at least 30 minutes before the traceback (all affected units for
  HA and cluster; a few incidents if recurring).
- **Raw** (unparsed) LINA syslogs from the syslog server, at least 30 minutes before the traceback.
- 4100/9300: raw FXOS syslogs, at least 10 minutes before the traceback.
- SNMP data (CPU, memory, interfaces, traps) and NetFlow traffic profile, at least 30 minutes before.
- For recurring tracebacks: console session output.
