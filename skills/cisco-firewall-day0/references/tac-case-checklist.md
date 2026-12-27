# High-Quality TAC Case

Goal: TAC can start working from the first update, without a round of questions.

## Case description template

```
Problem description
- Symptom (technical):   <exact error text / affected flows / what works and what does not>
- Business impact:       <users, sites, services affected; workaround in place?>
- Timeline:              <start time + time zone; one-time or recurring; last occurrence>
- Recent changes:        <upgrade, deployment, configuration, traffic, environment>

Environment
- Products and versions: <FMC x.y.z, FTD x.y.z, FDM, ASA x.y(z), FXOS x.y(z), Snort 2/3, VDB>
- Platform:              <for example Secure Firewall 3130, Firepower 4145, FTDv on Azure>
- Deployment:            <Standalone | HA | Cluster>, <Routed | Transparent>, <Native | Multi-Instance>,
                         <Single | Multi-Context (ASA)>, managed by <FMC | cdFMC | FDM | ASDM/CLI>
- Topology:              <logical diagram of the affected flow attached>

Troubleshooting already done
- <steps, documents followed, results>
- <bugs, Security Advisories or Field Notices checked, and why they match or not>

Attachments
- <file name> - <what it is> - <time it was collected, time zone>
```

## Attachments per platform

| Platform | Attach |
|---|---|
| FMC | FMC troubleshoot bundle. |
| FTD | FTD troubleshoot bundle (generated from FMC or FDM, or from the CLI). |
| ASA | `show tech-support` output. |
| FXOS on Firepower 4100/9300 | **Chassis** bundle and **module** bundle. |
| FXOS on the other platforms (1000, 1200, 2100, 3100, 4200) | `show tech-support fprm detail`. |
| Data plane (FTD/ASA) | LINA syslogs at level 6 (Informational), captures, `show conn` file, topology. See [symptom-data.md](symptom-data.md). |

How to generate them:
[Troubleshoot Firepower File Generation Procedures](https://www.cisco.com/c/en/us/support/docs/security/sourcefire-defense-center/117663-technote-SourceFire-00.html).

## DOs

- Describe the problem with as many technical details as possible.
- List the troubleshooting steps you already followed and their results.
- Upload the troubleshoot bundles (FXOS, FMC, FTD) or the ASA show tech.
- Collect ASA or FTD (LINA) syslogs at level 6 (Informational).
- For data plane issues:
  - Isolate whether the issue is Snort-related (Prefilter Fastpath helps to isolate LINA vs Snort).
  - **Correlation is key**: simultaneous captures on source, destination, firewall ingress and firewall egress
    (be aware of Flow Offload), with trace, plus the LINA syslogs.
  - `show conn` / `show conn detail` redirected to `disk0:` from an SSH session.
  - A logical topology of the affected flow.
- For UI errors: a screenshot of the error.
- For performance issues: screenshots of the Health Monitor.
- For an unexpected reload: `show crashinfo` and the core files (on FTD, `/ngfw/var/common` and
  `/ngfw/var/data/cores`).
- For a one-time event RCA: the timestamp and the time zone of the incident.

## DON'Ts

- Do not provide generic or vague problem descriptions.
- Do not collect captures and logs from different times that cannot be correlated.
- Do not forget the LINA syslogs, especially for data plane problems.
- Do not provide generic or outdated topologies.
- Do not apply risky procedures unless they are officially recommended in a defect or by TAC. See
  [risky-procedures.md](risky-procedures.md).
