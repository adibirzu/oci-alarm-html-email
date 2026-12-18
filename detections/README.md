# Optional Audit detections

These are review queries, disabled by default. Replace the group placeholder with an authorized Audit log group. Check the actual Event spelling and case in Log Explorer, filter to the right response status and lifecycle phase, and validate against known change tickets before scheduling. A match can represent an attempted operation. A record count is not a count of successful changes.

| Search | Starting rule | Investigation |
|---|---|---|
| [Privilege changes](privilege.ocl) | Any match in five minutes | Compare the policy diff and group membership with the approved change. Check whether the actor granted themselves access. |
| [New credentials](credentials.ocl) | Any unexpected issuance | Confirm the owner and automation window. Correlate with privilege changes by actor, source and time. Never include secret values in dimensions. |
| [Monitoring control changes](audit-controls.ocl) | Any removal in a protected compartment | Check delivery gaps, connector status and alarm history through an independent monitoring path. |

Use one saved search and unique metric per rule. Keep the table dimensions and split RAW notifications. A useful dashboard shows match counts per five minutes by rule, top actors and last successful scheduler runs. Investigate stale ingestion separately from zero matches. Verify actor and source handling against privacy requirements before using them as dimensions.

## Pick a use case

The built-in continuous connector deliberately selects only the stack renderer policy. These searches require a separate authorized feed containing the relevant events. Do not remove the filter on the working pilot. For each additional rule, use its own search and metric and configure a dedicated alarm path. The current module manages one scheduled search per stack.

| Search | Starting rule | What to check before escalating |
|---|---|---|
| [Network changes](network.ocl) | Review any rule-set mutation on a protected network | Compare previous and current sources, ports, protocols, direction and target. A change does not establish exposure. |
| [Object Storage](storage.ocl) | Review a bucket change or pre-authenticated request | Verify scope, owner, expiry and approved sharing. Never forward a signed URL. |
| [Container restarts](restart.ocl) | More than two requests in five minutes per group | Check work requests, maintenance records and service health. Group by target first if you need a per-instance count. |

Run `python3 scenarios.py` from the repository root. Each synthetic case uses three runs, a five-minute query window and a three-minute offset. The first run counts three records across two streams, the next counts one, and the final run is empty. The simulation tests grouping and window selection. It does not interpret arbitrary OCL or publish metrics.

On 18 December 2026 all six query templates executed against the same isolated five-minute Log Analytics window from the previous day. The privilege query returned one UpdatePolicy match. The other five queries each returned zero rows. Only the dedicated policy rule was exercised through the live alarm and mailbox. Validate each additional source and its field mappings using approved positive and negative controls.
