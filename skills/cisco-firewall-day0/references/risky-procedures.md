# Risky Procedures

Do **not** apply or recommend these actions unless a public Cisco document or defect recommends them for this exact
symptom, or Cisco TAC asks for them. They can cause an outage, lose configuration or data, or destroy the evidence
that is needed for the root cause.

| Action | Why it is risky |
|---|---|
| Database deletions, and file deletions, updates or modifications | Can corrupt the FMC/FTD database or configuration, break upgrades and deployments. |
| Breaking FTD HA | Traffic interruption, configuration loss on the standby unit, and a re-sync is needed. |
| Stopping, killing or restarting processes (including FXOS `pmon stop/start`) | Traffic or management interruption; can leave services in an inconsistent state and clear the evidence. |
| Re-imaging a device | Removes the configuration, the logs and the core files. |
| Unregistering an FTD device | Removes the device policies and history from the FMC; re-registration and re-deployment are needed. |
| Upgrading or downgrading (toggling) the Snort version | Policy conversion and a Snort restart; inspection interruption. |
| Breaking FMC HA | Synchronization loss; re-forming HA can take a long time. |
| Reload/reboot of an FTD with a high ACE count | Long boot and policy compile time; extended outage. |

Before any of these actions:

1. Collect the troubleshoot bundles and the other evidence first.
2. Confirm the official recommendation (document link or bug ID).
3. Plan a maintenance window and a rollback.
