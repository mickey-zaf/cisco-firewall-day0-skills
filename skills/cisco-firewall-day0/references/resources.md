# Day-0 Toolbox

TS = Troubleshooting. Resources that need a Cisco account are marked with (login).

| Resource | When to use it | Link |
|---|---|---|
| **TS Guides** | Step-by-step troubleshooting of a product area (FXOS, ASA, FTD, FMC). Start here for most symptoms. | FXOS for FTD: <https://www.cisco.com/c/en/us/td/docs/security/firepower/2100/troubleshoot_fxos/b_2100_CLI_Troubleshoot.html><br>FXOS for ASA: <https://www.cisco.com/c/en/us/td/docs/security/asa/fxos/troubleshoot/asa-fxos-troubleshoot.html> |
| **Troubleshooting articles (KCS + published technotes)** | Symptom-specific articles: error messages, log lines, known scenarios. Cisco publishes Knowledge-Centered Service (KCS) articles together with the technotes. | FTD: <https://www.cisco.com/c/en/us/support/security/firepower-ngfw/products-tech-notes-list.html><br>FMC: <https://www.cisco.com/c/en/us/support/security/defense-center/products-tech-notes-list.html><br>ASA: <https://www.cisco.com/c/en/us/support/security/adaptive-security-appliance-asa-software/products-tech-notes-list.html><br>Secure Firewall 4200: <https://www.cisco.com/c/en/us/support/security/secure-firewall-4200-series/products-tech-notes-list.html><br>Other platforms have the same `products-tech-notes-list.html` page. |
| **Compatibility Guides** | Supported FMC/FTD versions, hardware, FXOS, integrations; ASA/ASDM/FXOS combinations. | FTD/FMC: <https://www.cisco.com/c/en/us/td/docs/security/secure-firewall/compatibility/threat-defense-compatibility.html><br>ASA: <https://www.cisco.com/c/en/us/td/docs/security/asa/compatibility/asamatrx.html><br>FXOS 4100/9300: <https://www.cisco.com/c/en/us/td/docs/security/firepower/fxos/compatibility/fxos-compatibility.html> |
| **Release Notes** | Resolved and open bugs per version, upgrade guidelines and impact. Use `scripts/fixed_bugs_from_release_notes.py` to list resolved bugs. | All release notes: FTD/FDM <https://www.cisco.com/c/en/us/support/security/firepower-ngfw/products-release-notes-list.html>, FMC <https://www.cisco.com/c/en/us/support/security/defense-center/products-release-notes-list.html>, ASA <https://www.cisco.com/c/en/us/support/security/adaptive-security-appliance-asa-software/products-release-notes-list.html> |
| **Bug Search Tool** (login) | Known defects by symptom, error message and software version. The authoritative source for defects. | <https://bst.cloudapps.cisco.com/bugsearch> |
| **Security Advisories** | Security vulnerabilities (PSIRT, CVE): affected and fixed releases, workarounds. | <https://sec.cloudapps.cisco.com/security/center/publicationListing.x> |
| **Field Notices** | Significant non-security hardware or software issues that need customer action (upgrade, workaround, RMA). | <https://www.cisco.com/c/en/us/support/field-notices/index.html> |
| **CL On-Demand Library** (login) | Cisco Live presentations and recordings on Secure Firewall architecture and troubleshooting. | <https://www.ciscolive.com/on-demand/on-demand-library.html> |
| **SalesConnect Presentations** (login, if you have access) | Cisco Secure Firewall presentations; search for `ngfw emea workshop`. | <https://salesresources.cisco.com> |

## Frequently used documents

| Document | Use |
|---|---|
| [Troubleshoot Firepower File Generation Procedures](https://www.cisco.com/c/en/us/support/docs/security/sourcefire-defense-center/117663-technote-SourceFire-00.html) | Generate FMC, FTD, FDM and FXOS troubleshoot files. |
| [Collect Logs for Firepower Common Issues](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/220998-collect-logs-for-firepower-common-issues.html) | Data to collect per common issue. |
| [Troubleshoot an Unresponsive Cisco Secure Firewall](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/223274-troubleshoot-an-unresponsive-cisco.html) | Unresponsive device, disk checks, important files. |
| [Use Firepower Threat Defense Captures and Packet Tracer](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/212474-working-with-firepower-threat-defense-f.html) | Captures with trace, packet-tracer. |
| [Analyze Firepower Firewall Captures to Troubleshoot Network Issues](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/215092-analyze-firepower-firewall-captures-to-e.html) | Read and correlate captures. |
| [Collection of Core Files From a Firepower Threat Defense Device](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/216245-collection-of-core-files-from-a-firepowe.html) | Copy core files and other files off the FTD. |
| [Collect Data for Root Cause Analysis of Software Traceback/Crash in Secure Firewall](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/224669-collect-data-for-root-cause-analysis-of.html) | Crashinfo, core and minidump files; data for a crash RCA. |
| [Troubleshoot Unexpected Secure Firewall and Firepower Reboot](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/217663-troubleshoot-asa-or-ftd-unexpected-reloa.html) | Unexpected reboot workflow per platform. |
| [Verify Firepower Software Versions](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/217884-verify-firepower-software-versions.html) | Find every software version (FMC, FTD, FXOS, VDB, Snort). |
| [Verify Firepower Mode, Instance, Availability, Scalability Configuration](https://www.cisco.com/c/en/us/support/docs/security/firepower-ngfw/217901-verify-firepower-mode-instance-high-av.html) | Find the deployment: firewall mode, multi-instance, HA, cluster. |

## Search tips

- Search the exact error text in quotes, without device-specific values (IP addresses, IDs, timestamps).
- In the BST, filter by product and the installed version, then check "Known Affected Releases" and
  "Known Fixed Releases".
- When a defect matches, check the symptom **and** the conditions. Apply the documented workaround or plan the
  upgrade to a fixed release.
