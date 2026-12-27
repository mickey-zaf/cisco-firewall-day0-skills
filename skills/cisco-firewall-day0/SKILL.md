---
name: cisco-firewall-day0
description: Day-0 (self-service) troubleshooting of Cisco Secure Firewall - Firewall Threat Defense (FTD), Firewall Management Center (FMC), Firewall Device Manager (FDM), ASA and FXOS. Guides the user through a 5-step workflow (symptom, evidence, configuration and compatibility, known defects / Security Advisories / Field Notices, supported fix), uses the Cisco Firewall Troubleshoot Bundle Extractor to read troubleshoot bundles, lists resolved bugs from release notes, and, if the issue is not resolved, drafts a high-quality Cisco TAC case description with the data to attach. Use when a Secure Firewall, FTD, FMC, FDM, ASA or FXOS problem must be investigated, when a troubleshoot bundle or show tech must be analyzed, or when a TAC case must be prepared.
license: Apache-2.0
metadata:
  version: "1.0"
  repository: https://github.com/CiscoDevNet/cisco-firewall-day0-skills
---

# Cisco Secure Firewall Day-0 Troubleshooting

**Day-0 resolution**: the issue is identified, troubleshot and resolved with Cisco resources and tools, without
engaging Cisco TAC. When Day-0 is not possible, the goal changes to a TAC case that is ready to work from the first
update.

This skill is a **sample baseline**: adapt and validate it for your environment. Extend it with your own topology,
naming, change process and approved tools.

## Guardrails (always apply)

1. **Data privacy.** Troubleshoot bundles, show tech files, captures and logs contain configuration, IP addresses,
   user names and other sensitive data. Use this skill only with an AI tool that your organization approved for that
   data. Never upload customer data to public websites, public repositories or unapproved tools.
2. **Read-only first.** Suggest read-only commands (`show`, `dir`, `more`, log reads). Anything that changes the
   device needs an explicit warning, the expected impact and a maintenance window.
3. **No risky procedures.** Never recommend the actions in [references/risky-procedures.md](references/risky-procedures.md)
   unless a public Cisco document or defect for this exact symptom recommends it, or TAC asks for it. Say which one.
4. **Explain every command.** For each command, explain each keyword or option, where to run it (ASA CLI, FTD CLISH
   `>`, FTD diagnostic CLI / LINA `#`, FTD expert mode, FMC expert mode, FXOS) and what a good and a bad result look
   like. If you are not sure that a command exists on that platform and version, say so.
5. **Cite sources.** Base conclusions on evidence (log lines, outputs) and public Cisco documents. Quote the exact
   log line and file, and link the document or the bug ID. Do not invent bug IDs, commands, file paths or URLs.
6. **Time matters.** Always ask for the incident timestamp **and time zone**. Check the device time zone before you
   compare logs: some logs are in UTC and others in local time.

## Workflow

Follow the steps in order. Keep a short running summary of facts, open questions and evidence.

### Step 1 - Identify the symptom

Collect the facts. Ask only for what is missing:

- Symptom in technical terms (error text, affected flows, what works and what does not).
- Business impact and urgency.
- Timeline: when it started, one-time or recurring, timestamp and time zone, recent changes (upgrade, deployment,
  traffic, configuration, environment).
- Products and versions: FMC, FTD, FDM, ASA, FXOS, Snort 2 or Snort 3, VDB.
- Platform: Firepower 1000/2100/4100/9300, Secure Firewall 1200/3100/4200, virtual (FTDv/ASAv, cloud), ISA 3000.
- Deployment: Standalone, High Availability, Cluster, Routed or Transparent, Multi-Instance, Multi-Context (ASA),
  managed by FMC, cdFMC or FDM.

Classify the symptom: data plane (traffic), management plane (UI, deployment, registration, upgrade), platform
(reboot, hardware, disk), performance (CPU, memory, throughput), or HA/cluster.

**Routing to domain skills.** If a domain skill from the table below is installed and matches the symptom, use it
for the detailed analysis, and come back to steps 4-5 of this workflow.

| Symptom | Domain skill (if installed) |
|---|---|
| Unexpected reboot, reload, restart, traceback, crash | `cisco-firewall-unexpected-reload` |
| High CPU, memory, drops, slow throughput | `cisco-firewall-performance` (example, not included - build it with `_template`) |
| Packet captures (pcap) to analyze | `pcap-analysis` (example, not included - build it with `_template`) |

### Step 2 - Troubleshoot and collect evidence

1. Search the **TS (Troubleshooting) guides** and **Cisco troubleshooting articles** (KCS articles and published
   technotes) for the symptom. See [references/resources.md](references/resources.md).
2. If the user has a troubleshoot bundle (FTD, FMC, FXOS chassis/module) or an ASA show tech, follow
   [references/bundle-analysis.md](references/bundle-analysis.md).
3. Otherwise, ask for the specific outputs that the symptom needs. See
   [references/symptom-data.md](references/symptom-data.md).
4. Summarize the evidence: file, timestamp, exact line, and what it means.

### Step 3 - Check configuration and compatibility

- Check the versions against the **Compatibility Guides** (FMC-FTD, FXOS-ASA/FTD, ASA-ASDM, hardware, integrations).
- Check the relevant configuration against the configuration guide for that version.
- Check whether the symptom started after a change (deployment, upgrade, new feature).

### Step 4 - Search known defects, Security Advisories and Field Notices

- **Bug Search Tool (BST)**: search by symptom keywords, error text and software version. Check that the symptom,
  conditions and affected version of the defect match the case.
- **Release Notes**: list the resolved bugs for the train and the versions after the current one:

  ```
  python scripts/fixed_bugs_from_release_notes.py --product ftd --train 7.6 --after 7.6.2 --keyword "reload|traceback" --cache rn_cache
  ```

  The script finds the release notes on the Cisco release notes list page of the product, so it also works for
  older trains (multi-page release notes) and new ones. Options: `--product` (asa, ftd, fmc, fdm), `--train`
  (release train, for example 9.22, 7.6, 10.1), `--list` (with `--product`: show the available trains), `--after`
  (only versions newer than the installed one), `--up-to` (only versions up to the upgrade target), `--keyword`
  (regular expression on the headline, case-insensitive), `--bug` (look up specific bug IDs), `--format` (table,
  csv, json), `--cache` (folder to save the downloaded pages and reuse them; release notes pages are several MB),
  `--url` / `--html` (another page or a saved copy). Release notes list a selection of bugs; the BST is the
  authoritative source. Entries marked `*` apply only to the builds or products in the note under the table (the
  filters compare versions, not builds).
- **Security Advisories** (PSIRT): security vulnerabilities (CVE), affected and fixed releases, workarounds.
- **Field Notices**: significant non-security hardware or software issues that need customer action (upgrade,
  workaround, RMA).

### Step 5 - Apply and verify a supported fix or workaround

- Recommend only fixes or workarounds from a public Cisco document or defect, or a configuration correction.
- Give a verification step for each action (what output or behavior proves the fix).
- If the issue is resolved, write a short **Day-0 report** (below).
- If the issue is not resolved, or a step needs a risky procedure, **engage TAC**: draft the case with
  [references/tac-case-checklist.md](references/tac-case-checklist.md).

## Output formats

### Day-0 report

```
Symptom:        <one line>
Environment:    <products, versions, platform, deployment>
Evidence:       <file / command - timestamp - exact line - meaning>
Root cause:     <confirmed or most likely, with confidence>
Fix/workaround: <action, source document or bug ID>
Verification:   <what proved the fix>
Follow-up:      <upgrade target, monitoring, documentation>
```

### TAC case draft

Use the template in [references/tac-case-checklist.md](references/tac-case-checklist.md). Fill in what is known,
mark the missing items as `TO COLLECT`, and list the files to attach for this symptom.

## References

- [references/resources.md](references/resources.md) - Day-0 toolbox: what to use and when.
- [references/bundle-analysis.md](references/bundle-analysis.md) - extract a bundle and where to look first.
- [references/symptom-data.md](references/symptom-data.md) - data to collect per symptom type.
- [references/tac-case-checklist.md](references/tac-case-checklist.md) - high-quality TAC case: anatomy, attachments, DOs and DON'Ts.
- [references/risky-procedures.md](references/risky-procedures.md) - actions to avoid unless officially recommended.
- [scripts/fixed_bugs_from_release_notes.py](scripts/fixed_bugs_from_release_notes.py) - resolved bugs from ASA, FTD, FMC and FDM release notes.
