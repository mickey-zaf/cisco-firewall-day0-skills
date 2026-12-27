---
# Copy this folder to skills/<your-skill-name>/ and replace every <...> placeholder.
# name: lowercase letters, digits and hyphens; must match the folder name.
name: <cisco-firewall-domain>
# description: what the skill does AND when to use it. Agents load the skill based on this text, so list the
# symptoms, error messages, log files and keywords that users mention. Maximum 1024 characters.
description: Troubleshoot <domain, for example policy deployment failures> on Cisco Secure Firewall <products>. Use when <symptoms, error messages, keywords>.
license: Apache-2.0
metadata:
  version: "0.1"
  based-on: <public Cisco document URL(s)>
---

# <Domain> Troubleshooting

One or two sentences: the scope of this skill and the public Cisco documents it is based on.

## Guardrails

- **Data privacy**: bundles and logs contain sensitive data. Use only an AI tool approved by your organization.
- **Read-only**: suggest read-only commands. Warn about impact for anything else.
- **No risky procedures** unless a public Cisco document or defect for this symptom, or TAC, recommends them.
- **Explain every command** (keywords, where to run it, good vs bad result). Do not invent commands, paths or bug IDs.
- **Cite evidence**: file, timestamp with time zone, exact line.
- If the `cisco-firewall-day0` skill is installed, use it for defects, Security Advisories, Field Notices and the
  TAC case draft.

## Workflow

### 1. Facts to collect

- Symptom, timestamp and time zone, versions, platform, deployment.
- <domain-specific facts, for example the deployment ID, the policy name, the upgrade package>

### 2. Data to collect

| Platform | Files / outputs |
|---|---|
| <FMC / FTD / ASA / FXOS> | <troubleshoot bundle, show commands> |

### 3. Analysis

Describe the decision tree. For each branch: what to look for, where (file or command), and what it means.

| Check | Where | Good | Bad / next step |
|---|---|---|---|
| <check> | <file or command> | <expected> | <finding and next step> |

### 4. Known issues

Bug Search Tool keywords for this domain: <keywords>.

### 5. Escalation

The data TAC needs for this domain, in addition to the standard bundles.

## References

- [references/<topic>.md](references/<topic>.md) - <detailed content, loaded only when needed>

## Scripts (optional)

- [scripts/<script>.py](scripts/<script>.py) - <deterministic parsing or retrieval task; standard library only if
  possible; read-only>
