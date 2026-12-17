# Optional Audit detections

These are review queries, disabled by default. Replace the group placeholder with an authorized Audit log group. Check the actual Event spelling and case in Log Explorer, filter to the right response status and lifecycle phase, and validate against known change tickets before scheduling. A match can represent an attempted operation. A record count is not a count of successful changes.

| Search | Starting rule | Investigation |
|---|---|---|
| [Privilege changes](privilege.ocl) | Any match in five minutes | Compare the policy diff and group membership with the approved change. Check whether the actor granted themselves access. |
| [New credentials](credentials.ocl) | Any unexpected issuance | Confirm the owner and automation window. Correlate with privilege changes by actor, source and time. Never include secret values in dimensions. |
| [Monitoring control changes](audit-controls.ocl) | Any removal in a protected compartment | Check delivery gaps, connector status and alarm history through an independent monitoring path. |

Use one saved search and unique metric per rule. Keep the table dimensions and split RAW notifications. A useful dashboard shows match counts per five minutes by rule, top actors and last successful scheduler runs. Investigate stale ingestion separately from zero matches. Verify actor and source handling against privacy requirements before using them as dimensions.
