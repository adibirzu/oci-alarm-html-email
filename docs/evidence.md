# OCI pilot verification

[OCI Console screenshots and configuration checks](console.md)

## Hardened Function test on 18 December 2026

The pilot used the [Function source at 8ad4bda](https://github.com/adibirzu/oci-alarm-html-email/tree/8ad4bda3b77e9d45b3ee325f97a4d52a6f66e94f/function). All six files in the private build commit matched the public source ZIP. OCI DevOps built and tested the image on its native runner and published it to private OCIR. The active Function digest matched the registry. The temporary source push token was revoked and its absence verified.

During the upgrade the stack preserved the existing policy description to prevent an early trigger. Once the image was active, restoring the description through IAM generated the real event. The policy statements were identical before and after. The public stack files were then restored and verified byte for byte. A follow-up plan showed no policy changes. It reported build progress and a digest to resolve during apply. That plan was not applied.

The recurring task, connector and alarm remained in place. No manual upload, metric post, direct Function invocation or test email was used. Times below are UTC.

| Time | Evidence |
|---|---|
| 07:48:42 | Resource Manager apply succeeded |
| 07:49:03 | Audit recorded UpdatePolicy with HTTP 200 |
| By 07:52 | Log Analytics returned one matching record |
| 07:55:00 | Scheduled search published a single point with value 1 |
| 07:58:23 | Monitoring entered FIRING |
| 07:59:08 | Email Delivery submission returned HTTP 200 |
| 07:59:22 | Outlook received the HTML FIRING email |
| 08:12:22 | Monitoring automatically reset to OK |
| 08:12:24 | Email Delivery submission returned HTTP 200 |
| 08:12:33 | Outlook received the HTML RESET email |

Connector Hub counted one message read and one written, with zero source and target errors. Audit and Log Analytics matched on policy, event time to the millisecond and source IP. The metric dimensions matched the task, search ID, search name, operation, actor and source.

Function logs showed a successful Object Storage read, reservation write, email submission and final state write for each transition. Another invocation at 07:59:54 read state without a second submission. The mailbox check found one message per transition.

Both messages contained the same six columns and current dimensions. The event and search name remained visible. The actor, source IP and both identifiers each read `Masked`. The two receipts were 13 minutes 11 seconds apart. RESET warned that it did not confirm incident resolution.

This test verifies the live delivery path for this event. It does not establish exactly-once delivery, an SLA, historical fallback for missing dimensions or production readiness. See [operating limits](readiness.md).

## Initial test on 17 December 2026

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
- RESET was automatic. Both messages included current dimensions. This run did not exercise historical fallback for an empty RESET. The description stayed changed until the next day’s test.

## What failed during setup

The first task creation failed on the saved search. The revised search retained compartment scope, dashboard settings and a five-minute time selection. The first execution failed while the root policy contained a Terraform resource path. The corrected grant uses the task OCID from scheduled_task_id.

This is a single demonstration in one region. It does not establish a delivery SLA, complete Audit coverage, exactly-once processing or production readiness. Monitor invocation failures and late events. Reapplying Terraform can reconcile the policy description and generate a new alert.

[Reproduce the test](continuous.md) · [Review IAM](../orm/IAM.md)

## Independent readback on 18 December 2026

The original event was retrieved again from Audit and matched to the Log Analytics record by resource, time to the millisecond and source IP. The Monitoring series matched the task, search, actor and source. Alarm history and two Outlook HTML receipts matched the timeline above. This readback used the original records. It did not trigger a new policy change.

The [six use-case queries](../detections/README.md) were run on the same isolated log window. Only the privilege query had a positive result. The original delivery used the earlier renderer. Review the [release checks](readiness.md) before relying on any newer version.
