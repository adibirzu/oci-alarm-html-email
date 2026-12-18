# OCI pilot verification

On 17 December 2026 a description-only edit to the demo renderer policy produced a real UpdatePolicy event. The permissions did not change. There was no manual log upload, metric submission or email. All times are UTC and rounded down to the second.

| Time | Observation |
|---|---|
| 18:47:07 | OCI Audit recorded UpdatePolicy with HTTP 200 |
| 18:49:44 | Log Analytics showed one Audit row by this time |
| 18:55:00 | The scheduled task published one match |
| 18:58:07 | Monitoring entered FIRING |
| 19:00:32 | Outlook received FIRING after an automatic retry |
| 19:12:16 | Monitoring reset to OK |
| 19:12:39 | Outlook received RESET |

## What was correlated

- The Audit response was HTTP 200. The policy OCID, timestamp including milliseconds and source IP matched the record in Log Analytics. The connector read one matching message. Its read and target error counters were zero during ingestion.
- The task ran every five minutes with a three-minute offset. The matching metric had value 1 and included the actual task ID, saved search ID, event, user, source IP and search name. Subsequent executions succeeded without a second matching point during this test.
- The initial invocation returned HTTP 503 after 30 seconds. The automatic retry began at 18:59:38. Email Delivery accepted FIRING at 19:00:01 and RESET at 19:12:19. Outlook received both HTML messages with identical six-field rows. Mailbox receipt, Monitoring transition and evaluation times are different.
- RESET was automatic. Both messages included current dimensions. This run did not exercise historical fallback for an empty RESET. The policy description remained changed.

## What failed during setup

The first task creation failed on the saved search. The revised search retained compartment scope, dashboard settings and a five-minute time selection. The first execution failed while the root policy contained a Terraform resource path. The corrected grant uses the task OCID from scheduled_task_id.

This is a single demonstration in one region. It does not establish a delivery SLA, complete Audit coverage, exactly-once processing or production readiness. Monitor invocation failures and late events. Reapplying Terraform can reconcile the policy description and generate a new alert.

[Reproduce the test](continuous.md) · [Review IAM](../orm/IAM.md)

## Independent readback on 18 December 2026

The original event was retrieved again from Audit and matched to the Log Analytics record by resource, time to the millisecond and source IP. The Monitoring series matched the task, search, actor and source. Alarm history and two Outlook HTML receipts matched the timeline above. This readback used the original records. It did not trigger a new policy change.

The [six use-case queries](../detections/README.md) were run on the same isolated log window. Only the privilege query had a positive result. The original delivery used the earlier renderer. Review the [release checks](readiness.md) before relying on any newer version.
