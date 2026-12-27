# Cisco Secure Firewall Day-0 Skills

> **Sample.** This repository is an example and a starting point (baseline) for building your own skills.
> Download it and adapt it to your environment. It is not a Cisco product, it is not supported by Cisco TAC, and
> there is no commitment to update, extend or maintain it.

Sample agent skills that help you troubleshoot Cisco Secure Firewall issues yourself (**Day-0 resolution**) and,
when you need Cisco TAC, open a high-quality case from the start.

**Day-0 resolution**: the issue is identified, troubleshot and resolved with Cisco resources and tools, without
engaging Cisco TAC.

The skills follow the open [Agent Skills](https://agentskills.io) format (`SKILL.md` + `references/` +
`scripts/`) and work with AI agents that support it, for example GitHub Copilot and Claude Code. They are a
**baseline**: extend them with your own environment, procedures and approved tools.

## Skills

| Skill | Purpose |
|---|---|
| [cisco-firewall-day0](skills/cisco-firewall-day0/SKILL.md) | **Hub.** Generic Day-0 workflow for FTD, FMC, FDM, ASA and FXOS: symptom → evidence → configuration and compatibility → known defects, Security Advisories, Field Notices → supported fix. Analyzes troubleshoot bundles, lists resolved bugs from release notes, and drafts a TAC case when needed. Routes to domain skills when they are installed. |
| [cisco-firewall-unexpected-reload](skills/cisco-firewall-unexpected-reload/SKILL.md) | **Domain skill.** Unexpected reboots, reloads and crashes: reboot scope, platform-specific checks, reset reasons, hardware and power, crash data. Includes a reboot timeline script. |
| [_template](skills/_template/SKILL.md) | Template to create your own domain skill. |

```
skills/
├── cisco-firewall-day0/                     hub
│   ├── SKILL.md
│   ├── references/                          resources, bundle analysis, symptom data, TAC case checklist, risky procedures
│   └── scripts/fixed_bugs_from_release_notes.py
├── cisco-firewall-unexpected-reload/        domain skill
│   ├── SKILL.md
│   ├── references/                          scope and uptime, platform paths, log files, reset reasons, hardware, power, crash data
│   └── scripts/reload_timeline.py
└── _template/SKILL.md
```

### Ideas for your own domain skills

Examples of domain skills you can build with [_template](skills/_template/SKILL.md). They are not included in this
repository:

| Skill | Scope |
|---|---|
| `cisco-firewall-performance` | High CPU (LINA, Snort), memory, block depletion, throughput, elephant flows |
| `pcap-analysis` | Analyze and correlate packet captures (ingress, egress, trace output) |
| `cisco-firewall-policy-deployment` | Policy deployment failures |
| `cisco-firewall-upgrade` | Upgrade and readiness check failures |
| `cisco-firewall-high-availability` | FTD failover and FMC HA |

## Installation

1. Download the repository: **Code > Download ZIP**, or `git clone https://github.com/CiscoDevNet/cisco-firewall-day0-skills.git`.
2. Copy the skill folders you need (for example `skills/cisco-firewall-day0` and
   `skills/cisco-firewall-unexpected-reload`) into the skills directory of your agent. Do not copy `_template`
   as it is.

| Agent | Project skills (one repository) | Personal skills (all projects) |
|---|---|---|
| GitHub Copilot | `.github/skills/`, `.claude/skills/` or `.agents/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Other agents | See the documentation of your agent | |

3. Install [Python 3.12 or later](https://www.python.org/downloads/) (the bundle extractor needs 3.12; the scripts
   in this repository need 3.9 or later and only the standard library).
4. Download the [Cisco Firewall Troubleshoot Bundle Extractor](https://github.com/CiscoDevNet/cisco-firewall-troubleshoot-extractor)
   to extract troubleshoot bundles.

Then ask your agent, for example: *"Our FTD 3130 rebooted last night at 02:10 CET. The troubleshoot bundle is in
C:\cases\ftd1. Find out why."*

## Scripts

Both scripts are read-only and use only the Python standard library. Run them with `--help` for all options.

```
# Release trains with release notes on cisco.com
python skills/cisco-firewall-day0/scripts/fixed_bugs_from_release_notes.py --product ftd --list

# Resolved bugs in FTD/FMC 7.6 releases newer than 7.6.2 with "reload" or "traceback" in the headline
python skills/cisco-firewall-day0/scripts/fixed_bugs_from_release_notes.py --product ftd --train 7.6 --after 7.6.2 --keyword "reload|traceback" --cache rn_cache

# Reboot timeline from extracted bundles
python skills/cisco-firewall-unexpected-reload/scripts/reload_timeline.py "device-troubleshoot_extracted"
```

Tests: `python -m unittest discover -s tests`

## Security and Privacy

Troubleshoot bundles, show tech files, captures and logs contain sensitive configuration, logs, network details and
other customer information.

- Use these skills only with an AI tool that your organization approved for this data.
- Keep the data in an authorized location and follow your organization's handling policies.
- Do not upload bundles or extracted data to public repositories or public tools.

The skills instruct the agent to suggest read-only commands, to explain every command, and to avoid risky procedures
(see [risky-procedures.md](skills/cisco-firewall-day0/references/risky-procedures.md)) unless they are officially
recommended. Always review the agent's suggestions before you run anything on a production device.

## Cisco Resources

- [Troubleshoot Firepower File Generation Procedures](https://www.cisco.com/c/en/us/support/docs/security/sourcefire-defense-center/117663-technote-SourceFire-00.html)
- [Troubleshoot Unexpected Secure Firewall and Firepower Reboot](https://www.cisco.com/c/en/us/support/docs/security/adaptive-security-appliance-asa-software/217663-troubleshoot-asa-or-ftd-unexpected-reloa.html)
- [Collect Data for Root Cause Analysis of Software Traceback/Crash in Secure Firewall](https://www.cisco.com/c/en/us/support/docs/security/secure-firewall-threat-defense/224669-collect-data-for-root-cause-analysis-of.html)
- [Cisco Bug Search Tool](https://bst.cloudapps.cisco.com/bugsearch)

## License and Support

This project is licensed under the [Apache License 2.0](LICENSE). The skills and scripts are provided as-is and are
not supported by Cisco TAC. The AI agent can make mistakes: verify its conclusions against the evidence and the
referenced Cisco documents.
