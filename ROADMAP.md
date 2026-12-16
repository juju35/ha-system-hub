# System Hub roadmap

Updated 2026-12-16. Keep this file current when a pull request changes the scope or ships a milestone. Record release details in the [changelog](CHANGELOG.md). Keep installation-specific names, identifiers and logs out of this file.

## Product scope

System Hub monitors Home Assistant, explains faults and supports maintenance. Keep direct management of lights, covers, thermostats and media players out of scope. Sentinel may interrupt power only through a supply switch explicitly configured by the owner for recovery.

## Delivered

- [x] [Cleanup classification, #239](https://github.com/juju35/ha-system-hub/pull/239). A provided entity with an unknown or unavailable state stays out of orphan counts and removal actions. Regression case: 29 unavailable and 28 unknown entities yield zero orphans. Recheck ownership before removal.
- [x] [Diagnostics and repairs, #240, v4.2.0](https://github.com/juju35/ha-system-hub/pull/240). Inspect automations, templates, scripts, dashboards, helpers and integration settings. Separate confirmed findings, uncertain references and incomplete scans. Require confirmation and revalidation for duplicate resource removal.
- [x] Protect existing and imported statistics, Energy references, community folders still in use and distinct dashboard resources. Keep computed references under manual review.

## In development · Sentinel 4.3.0

A shared gateway outage can make several devices unavailable together. A single device losing contact is insufficient evidence of a gateway failure. The owner chooses the policy for each monitored device.

- [x] Edit a rule in place, preserving other rules. Keep the existing default of one device. Choose the supply switch, outage delay, interruption duration and threshold per rule.
- [x] For a shared gateway, require the selected device and enough other distinct devices from the same configuration entry to be unavailable for the full delay. A threshold of four includes the selected device and three peers. Exclude the supply device, disabled devices and restored states.
- [x] Check the threshold, pause, maintenance and supply state again immediately before switching off. Cancellation consumes no attempt. Limit a shared switch to one cycle per check.
- [x] Show the affected count and threshold. Record how many affected devices are available at the next check, separately from the result of the switch command.
- [ ] Pass the full backend and frontend suites, compatibility checks and review before release.
- [ ] After release, verify existing rules retain their settings. Review the threshold with the owner before changing a live rule. Validate recovery from a naturally occurring outage without deliberately cutting power.

## Follow-up validation

- [ ] Check whether independent retry budgets for rules sharing one supply could cause closely spaced cycles across consecutive checks. Evaluate a common cooldown without changing independent supplies.
- [ ] Review cases where one configuration entry spans multiple physical gateways. Document when the entry is too broad to use as a gateway group.
- [ ] Revisit ambiguous Cleanup findings using anonymized regression cases. Keep incomplete inventories and dynamic references out of destructive actions.
