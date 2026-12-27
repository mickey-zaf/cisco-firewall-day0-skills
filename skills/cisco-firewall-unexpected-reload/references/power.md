# Power and Power Supply

Use this when the reset reason is `PowerOn`, `PowerCycleRequest`, `Reset due to bad voltage`, or `No time` with
`Reason: Unknown`. Possible causes: power supply shortages, power supply units (PSU), power cables, power
distribution units (PDU) in the rack.

## 1. Narrow down the scope

- Was the power loss a one-time issue or recurring?
- Does the firewall have redundant PSUs?
- Are the PSUs connected to different power sources and/or PDUs?
- Are other devices connected to the same power source and/or PDU?
- Did those devices also lose power?

## 2. If only the firewall is affected

- Check that the power cables are tightly connected to the power source and the chassis.
- Check that the cables are not damaged; replace them to exclude a cable problem.

## 3. If the chassis keeps rebooting

Collect these FXOS outputs a few times, then the chassis troubleshoot file:

```
scope chassis 1
show psu detail expand
scope psu 1
show stats history psu-stats detail expand
show stats psu-stats detail expand
exit
scope psu 2
show stats history psu-stats detail expand
show stats psu-stats detail expand
```

- `scope chassis 1`: enter chassis 1.
- `show psu detail expand`: all PSUs with model, serial, operational state, power and thermal status.
- `scope psu <n>`: enter PSU n.
- `show stats psu-stats detail expand`: current PSU statistics (input/output voltage and current).
- `show stats history psu-stats detail expand`: the same statistics over time. Look for drops or missing samples
  around the reboot time.
- `exit`: back to the chassis scope.

A good result: both PSUs operable, stable input voltage. A bad result: a PSU in a failed or inoperable state,
voltage drops, or gaps in the history around the reboot.
