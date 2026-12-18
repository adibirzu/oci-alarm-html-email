# Follow one policy update from Audit to Outlook

[OCI Console screenshots and configuration checks](console.md)

Use an isolated demo compartment. This pilot forwards UpdatePolicy events for the stack's own renderer policy only. The rule also matches changes to the description, failed attempts with the same target ID and legitimate administrative work. Check the response and changed statements before drawing conclusions.

![Architecture from Audit to Email Delivery](architecture.png)

## Before Apply

1. Onboard Log Analytics in the same region and create a dedicated log group. Protect its contents. Audit can contain the actor, address, request parameters and policy text. Limit access and configure retention before ingestion. Budget for continuous ingestion, scheduled queries, custom metrics and mail.
2. In Log Explorer select only the pilot compartment, exclude child compartments and set the last five minutes. Substitute your exact log group name below. Save as a dashboard-compatible Log Analytics search. Keep the scope filters and time selection. Record the saved search OCID and group OCID separately.

```text
'Log Source' = 'OCI Audit Logs' and 'Log Group' = 'YOUR_GROUP' and Event = 'UpdatePolicy'
| stats count as Matches by 'User Name', Event, 'Source IP'
```

3. Review [the IAM prerequisites](../orm/IAM.md). Preconfigure compartment-scoped task access for search, query, group and publishing. Review the additional root grant with a tenancy administrator. This example assumes that the provider can manage IAM in the home region. Confirm the sender, recipient and network path as described in [setup](../START.md).
4. Set the following in Resource Manager. Use the same namespace in IAM and Monitoring. Keep the MQL override empty. Use a unique metric name if another publisher shares the namespace.

| Input | Pilot setting |
|---|---|
| continuous_audit, create_function_policy, enable_schedule, enable_alarm | true |
| tenancy_ocid | stack tenancy, supplied by Resource Manager |
| audit_group_id | destination log group OCID |
| saved_search_ocid | scoped search OCID |
| metric_namespace, metric_name | your namespace, PolicyChangeMatches |
| interval_minutes, offset_seconds, repeat_count | 5, 180, -1 |
| threshold | 0 |
| preview_only, mask_ids, mask_identity | true, true, true for the first check |

5. Plan and inspect the connector, the task and the two policies. Apply only after review. Confirm the connector is ACTIVE, the next run advances and the task reports success. Initial executions can precede IAM propagation. Verify the policy principal is the task OCID, without the Terraform namespace path.
6. For live delivery, set preview_only to false with an approved test recipient and apply the reviewed plan. The Function masks resource identifiers when enabled. The original pilot retained actor and IP in private mail. Updated ORM defaults mask both. Review before opting out. This does not mask source logs or metric dimensions. Avoid forwarding or publishing raw screenshots.

## Test and troubleshoot

![Alert workflow](workflow.png)

1. Record UTC time. With authorization, change only the description of the renderer policy. Preserve the statements. A future Terraform apply may restore the description and generate another alert.
2. In Audit check UpdatePolicy, the target ID, response and actual state change. Compare the event time to the matching record in the dedicated group. Do not upload a file or publish a metric manually.
3. Check connector read and target error metrics, then check the next scheduled execution covering the event. The offset allows for ingestion latency. A late event can miss the window. Measure lag before selecting the offset and check Monitoring evaluation timing as well.
4. Verify the metric for this task, its dimensions, the split alarm history and both Outlook messages. A metric without subsequent data can reset after several evaluation cycles. A recovery below threshold may produce FIRING_TO_OK. RESET alone cannot tell you whether anyone reverted a policy.
5. For InvalidParameter on savedSearchId, inspect saved search type, scope and time selection. For a failed Query inspect Audit and the exact task principal. For empty mail check the topic subscription, invocation logs, sender status and suppressions. Check the mailbox directly.

## Stop the demo

Disable the alarm and set preview_only to true. To remove the recurring path, plan continuous_audit=false and enable_schedule=false together. Review removal of the connector, scheduled task and grants before applying. Verify no further executions. Review external grants, log data, state bucket, images and sender separately.

[Editable architecture](architecture.excalidraw) · [Editable workflow](workflow.excalidraw). Open either file in Excalidraw. Icons use Oracle Cloud Infrastructure stencils. The Logging symbol represents the connector's Logging source.
