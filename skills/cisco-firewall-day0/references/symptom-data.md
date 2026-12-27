# Data to Collect per Symptom

Always: incident timestamp **and time zone**, versions, platform, deployment, troubleshoot bundles (see
[tac-case-checklist.md](tac-case-checklist.md)). Collect the data **during or right after** the incident, so that
logs, captures and outputs can be correlated.

## Data plane (traffic drops, connectivity, slowness of specific flows)

1. **Isolate LINA vs Snort.** A Prefilter **Fastpath** rule for the affected flow sends it around the Snort engine.
   If the problem disappears, it is Snort-related (access control, intrusion, file, SSL policy, ...); if it stays,
   look at LINA (routing, NAT, interfaces, TCP normalization, ...).
   Fastpath disables inspection for that flow: scope it to the test flow, keep it temporary, and follow your
   security policy.
2. **Correlation is key.** Take **simultaneous** captures on the source, the firewall ingress interface, the
   firewall egress interface and the destination, with **trace** enabled on the firewall captures. With
   **Flow Offload**, offloaded flows are handled in hardware after the first packets and are not fully seen by the
   firewall captures.
   - [Use Firepower Threat Defense Captures and Packet Tracer](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/212474-working-with-firepower-threat-defense-f.html)
   - [Analyze Firepower Firewall Captures to Troubleshoot Network Issues](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/215092-analyze-firepower-firewall-captures-to-e.html)

   Example on the FTD diagnostic CLI (LINA) or ASA:

   ```
   capture CAPI type raw-data trace interface INSIDE match ip host 192.0.2.10 host 198.51.100.20
   capture CAPO type raw-data trace interface OUTSIDE match ip host 192.0.2.10 host 198.51.100.20
   ```

   - `CAPI` / `CAPO`: capture names (any name).
   - `type raw-data`: capture the packets as they are (default type).
   - `trace`: also record how LINA processes the first packets (ACL, NAT, route lookup, verdict).
   - `interface INSIDE`: the interface `nameif`.
   - `match ip host A host B`: capture only this pair in both directions. Use the real addresses as seen on that
     interface (before or after NAT).
   - Read with `show capture CAPI` and `show capture CAPI packet-number <n> trace`. Good: packets on both
     interfaces with an `ALLOW` result. Bad: packets on ingress only, or a `DROP` with a drop reason.
   - Export in pcap format, for example `copy /pcap capture:CAPI tftp://192.0.2.1` (or `ftp://...`), or download
     the capture from the FMC packet capture page (version 7.2 and later).
   - Remove the captures when done: `no capture CAPI`.
3. **LINA syslogs at level 6 (Informational)** for the same time window. They show connection builds and
   teardowns, denies and NAT. Raw (unparsed) syslogs are preferred.
4. **Connection table** from an **SSH session** (not the console: the console is slow, and a large `show conn`
   output can take hours):

   ```
   show conn | redirect disk0:show_conn
   show conn detail | redirect disk0:show_conn_detail
   ```

   - `show conn`: all connections through the firewall.
   - `detail`: adds the flags, initiator and responder, uptime, timeouts and bytes per connection. Check the flags
     legend at the top of the output.
   - `| redirect disk0:<file>`: write the output to a file on `disk0:` instead of the terminal.
   - Use: identify LINA-only vs Snort-inspected connections, top talkers, offloaded flows, half-open connections.
   - Upload the file to the case. On FTD, see
     [Collection of Core Files From a Firepower Threat Defense Device](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/216245-collection-of-core-files-from-a-firepowe.html)
     for how to copy files off the device.
5. A **logical topology** of the affected flow: source, destination, firewall interfaces, NAT, routing devices.
   Current, not generic.

## UI errors (FMC, FDM, FCM, ASDM)

- A screenshot of the error, with the time and the full page.
- The steps to reproduce.
- The FMC (or FDM) troubleshoot bundle generated **after** the error.

## Performance (CPU, memory, throughput)

- Screenshots of the FMC **Health Monitor** for the affected device, covering the incident and some time before
  (for example at least 30 minutes).
- The troubleshoot bundle generated **during** the problem.
- The traffic profile (top talkers, new connections per second) if available.

## Unexpected reboot / traceback (crash)

- `show crashinfo` (ASA, FTD diagnostic CLI) and the list of core files. On FTD, core files are in
  `/ngfw/var/common` and `/ngfw/var/data/cores` (expert mode); in the troubleshoot bundle, see the
  `for CORE in ...` outputs.
- Do not rename crashinfo, core or minidump files.
- References:
  - [Collect Data for Root Cause Analysis of Software Traceback/Crash in Secure Firewall](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/224669-collect-data-for-root-cause-analysis-of.html)
  - [Collection of Core Files From a Firepower Threat Defense Device](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/216245-collection-of-core-files-from-a-firepowe.html)
- If installed, use the `cisco-firewall-unexpected-reload` skill.

## One-time event (root cause analysis)

- The exact timestamp and time zone of the incident.
- Bundles generated as soon as possible after the event (logs rotate and can be overwritten).
- External logs that cover the event: syslog server (raw), SNMP and NetFlow data, adjacent devices.
