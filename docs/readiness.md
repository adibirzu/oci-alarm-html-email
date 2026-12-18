# Release checks and operating limits

This repository is an independent demonstration. The [two live runs](evidence.md) verified the IAM policy alert path, including a repeat with the hardened Function. Treat changes to source, dependencies, IAM, subnet, recipient or build as a separate release. A historical receipt does not qualify a new image.

## Before any promotion

1. Name the application owner, security reviewer, mailbox owner and on-call contact. Agree on data classification, retention, recovery time and alert latency. Use a separate test compartment and independent monitoring path. Keep the existing alert route active during evaluation.
2. Run `./verify.sh` with Python 3.12, OCI SDK, Ruff, Terraform, unzip, pip-audit and Gitleaks. See the [CI workflow](../.github/workflows/verify.yml) for versions. This verifies the actual ZIP inputs. No tenancy credentials are used. Review hosted results and require the check in branch protection before promotion.
3. Review the dependency tree and provider selections. The runtime base and direct Python packages are pinned. Transitive packages and provider ranges can change. Build an SBOM, scan the final image and review provenance and signatures under your release policy. Record the repository SHA, approved image digest and Terraform plan. Use a pinned ZIP instead of a moving main branch for change control.
4. Configure a private bucket with approved retention, encryption and deletion rules. Restrict publish, invocation and state writes. The alarm ID check does not authenticate a publisher. Remove unrelated topic subscriptions. Confirm sender authentication and test bounce and suppression handling. Inspect Function logs for sensitive SDK output before enabling broad access.
5. The updated stack defaults to preview and masks the user, source IP and resource IDs in newly rendered rows. Existing data remains sensitive. Use a new bucket or review previous objects before enabling a stricter policy. The Function does not sanitize upstream logs, metrics, subjects derived from valid event names, links, or arbitrary free text. Never include request bodies or tokens in dimensions.
6. Verify the scoped search with a known record and an unrelated negative control. Check matching times, ingestion delay, rule execution, metric dimensions, alarm history, invocation, submission and both inbox receipts. Record the exact deployed digest. Repeat under cold start, parallel delivery, throttling, sender rejection, exhausted retries, and state-store failure in an isolated environment. Confirm duplicate and loss rates against approved targets.

## State and recovery

The live handler reads the stream state, rejects equal or older committed timestamps, then attempts a conditional write with the prior ETag or an absent-object guard. Only the successful writer proceeds. It stores a 120-second reservation and the last committed state. This is longer than the stack's 60-second Function timeout. Do not extend the timeout past that reservation without redesigning it.

The submit call disables internal SDK retries. The final state is conditional on the reservation ETag. While the reservation is active, retries fail explicitly. After expiry a subsequent delivery can try again. Expiry never schedules a retry on its own. Concurrent notifications can arrive out of order. An ambiguous timeout or failure after submission can still duplicate mail on a later attempt.

If a stream stops advancing, compare alarm history, Function status, email acceptance and actual mailbox receipt before any replay. Do not delete the state object to force a resend. A newer event can supersede an earlier one. Preserve the affected window in the incident record. Escalate unresolved delivery manually through an independent channel. If loss or duplication is unacceptable, require a durable queue, replay controls, reconciliation and a tested dead-letter path before adoption.

## Operating checks

| Signal | Starting check | Owner response |
|---|---|---|
| Connector errors or ingestion lag | Compare the latest source and stored timestamps with the configured offset | Check the target group, policy and filter before adjusting the window |
| Scheduled task failed, paused or absent | Check Scheduled Task Execution Status and next execution over two expected intervals | Compare the saved search scope and actual task principal with IAM |
| Metric present, no transition | Inspect namespace, metric name, stream, threshold, pending duration and suppression | Check whether the alarm was already firing |
| Alarm changed, no receipt | Check subscription state, invocation errors, reservation, submission status, bounce and suppression data | Escalate to the mailbox owner and correlate by time without exposing payloads |
| Unexpected repeated delivery | Compare the stream key and submission times against committed state | Stop live delivery, preserve evidence and reconcile before replay |

Use independent health alerts. A break in this pipeline cannot reliably report itself through the same pipeline.

## Rollback drill

Switch the dedicated Function back to preview. Disable its alarm and keep the original route active. Restore the last reviewed image digest and matching config through a reviewed plan. The old renderer cannot safely read a pending reservation. Quiesce delivery and reconcile pending state before downgrading. Validate on a fresh isolated stream, verify FIRING and recovery and record approval before re-enabling live mail. Keep separately managed IAM, DNS, retention and deletion changes under their owners' procedures.
