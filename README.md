# OCI alarm email tables

> **Demo only.** This independent project is not an official Oracle product. It is not intended for production use. Customers who choose to use it in production assume full responsibility for that decision, including security, compliance, costs, support and operations.

[![Deploy to Oracle Cloud](https://oci-resourcemanager-plugin.plugins.oci.oraclecloud.com/latest/deploy-to-oracle-cloud.svg)](https://cloud.oracle.com/resourcemanager/stacks/create?zipUrl=https://raw.githubusercontent.com/adibirzu/oci-alarm-html-email/main/dist/oci-alert-orm.zip)

**Managed build** — choose a dedicated OCI DevOps repository containing the [build specification](build_spec.yaml) and [Function source](function/), its full commit SHA and a subnet. Resource Manager orchestrates a native x86 build, private OCIR delivery and digest-pinned Function deployment. A prebuilt image remains optional. Review [IAM](orm/IAM.md) and Plan before Apply. Preview is enabled by default. The alarm and optional schedule are disabled.

[Run the six Audit scenarios](detections/README.md) · [Review release and operations checks](docs/readiness.md) · [Read the production limitations](#reset-and-operational-limits)

## Continuous Audit demo

[OCI Console screenshots and configuration checks](docs/console.md)

[Two verified OCI tests and delivery timelines](docs/evidence.md) · The hardened Function delivered FIRING and automatic RESET to Outlook for a real IAM policy update. Both emails retained the operation and saved search name while masking the actor, source IP and two identifiers.

![IAM policy alert architecture](docs/architecture.png)

[Deployment and test steps](docs/continuous.md) · [Editable architecture](docs/architecture.excalidraw) · [Workflow](docs/workflow.png) · [Editable workflow](docs/workflow.excalidraw)

With `continuous_audit` enabled, Connector Hub filters the compartment Audit stream to updates of the renderer policy. A scheduled Log Analytics search publishes a metric for Monitoring. The default configuration leaves continuous collection off.

Start with the [source setup and launch steps](START.md). Follow the [Resource Manager guide](orm/README.md) or use the manual instructions below. Try the [Log Analytics demo](DEMO.md) offline first. The stack accepts an existing saved search. Configure scheduler permissions separately.

To rebuild the package after editing Terraform, run `(cd orm && zip -X ../dist/oci-alert-orm.zip README.md IAM.md build.tf main.tf variables.tf versions.tf schema.yaml)` and run the test suite.

Turn a raw Oracle Cloud Infrastructure Monitoring notification into an HTML investigation table. The Python Function uses resource principals, private Object Storage for stream state, and Email Delivery over HTTPS. This independent example is intended for a nonproduction pilot.

| Event | resourceId | User_Name | Source_IP | savedSearch | savedSearchId |
|---|---|---|---|---|---|
| updateuser | run-1 | ExampleUser | example-source | Administrative API Changes | example-search |

## 1. Run offline

Use Python 3.12 and an isolated environment. The tests mock cloud clients and require no tenancy credentials.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r function/requirements.txt
python -m unittest -v
```

## 2. Prepare a dedicated pilot

Use one region. Budget for Functions, registry, Monitoring, Notifications, email and storage. Use a separate compartment, a controlled test mailbox and a synthetic metric. Never send real logs or full identifiers to a public demo.

1. In Email Delivery create a domain for a sending subdomain you control. Generate a DKIM selector and publish the exact CNAME shown by OCI. Follow the [sender setup guide](https://docs.oracle.com/en-us/iaas/Content/Email/Tasks/managingapprovedsenders.htm) and configure the region's SPF record. Preserve existing DNS. Wait for active DKIM and an approved sender.
2. Create a private bucket with no public access. Set a lifecycle rule for state and previews based on your retention policy. The 24-hour lookup window in code does not delete objects.
3. Create a Functions application with HTTPS access to regional Object Storage and Email Delivery. Configure the Fn CLI and an authorized registry in the target region. Match the build architecture to the application. Review base images and dependencies.
4. Create a dedicated Notifications topic. Restrict publish and Function invocation permission. Create an INFO alarm in the test compartment using namespace `soc_pilot`, query `TableOnePilot[1m].max() > 0`, pending duration `PT1M`, split notifications per metric stream, RAW message format and this topic. If the Console needs a metric first, publish a seed with a distinct stream name before creating the alarm.
5. For existing Log Analytics scheduled searches, verify exactly which dimensions reach Monitoring. Add or map fields upstream if needed. The scheduled task ID can differ from the affected resource ID.

## 3. Deploy in preview mode

Confirm the active Fn context, registry and compartment before deployment. Supply private values through the shell environment, never through tracked files. Use the actual sender's compartment for SENDER_COMPARTMENT.

```sh
fn list contexts
cd function
fn deploy --app "$APP"
fn config function "$APP" soc-alert PILOT_PREVIEW 1
fn config function "$APP" soc-alert MASK_IDENTITY 1
fn config function "$APP" soc-alert MASK_RESOURCE_IDS 1
fn config function "$APP" soc-alert ALARM_ID "$ALARM_ID"
fn config function "$APP" soc-alert STATE_NAMESPACE "$STATE_NAMESPACE"
fn config function "$APP" soc-alert STATE_BUCKET "$STATE_BUCKET"
fn config function "$APP" soc-alert SENDER_COMPARTMENT "$SENDER_COMPARTMENT"
fn config function "$APP" soc-alert FROM_EMAIL "$FROM_EMAIL"
fn config function "$APP" soc-alert TO_EMAIL "$TO_EMAIL"
cd ..
```

## 4. Authorize one Function

An IAM administrator should review the following dynamic group rule and policies. Substitute actual identifiers privately. Use a dedicated email compartment because use email-family covers multiple resources. The operator also needs separate deployment and subscription privileges.

```text
ALL {resource.type = 'fnfunc', resource.id = '<FUNCTION_ID>'}

Allow dynamic-group AlarmMailPilot to manage objects in compartment id <STATE_COMPARTMENT> where all {target.bucket.name = '<BUCKET>', any {request.permission = 'OBJECT_READ', request.permission = 'OBJECT_CREATE', request.permission = 'OBJECT_OVERWRITE'}}
Allow dynamic-group AlarmMailPilot to use email-family in compartment id <SENDER_COMPARTMENT>
```

After IAM propagation, [subscribe the Function](https://docs.oracle.com/en-us/iaas/Content/Notification/Tasks/create-subscription-function.htm) to the topic. A direct email subscription on this topic forwards the original RAW payload independently. Keep any existing operational alert route intact.

## 5. Exercise the full path

The publisher requires permission to post metrics in the test compartment. The command below sends one synthetic point and may trigger alerts. Choose a fresh stream name for each run. Profile and region must match.

```sh
python metric.py --profile "$PROFILE" --region "$REGION" \
  --compartment "$METRIC_COMPARTMENT" --stream example-run-1 --publish
```

Inspect the alarm history and private preview/ objects. Treat HTML as untrusted. Verify the six cells, timestamp and state. After verifying sender and recipient, enable mail and repeat the command using another stream name.

```sh
fn config function "$APP" soc-alert PILOT_PREVIEW 0
```

Stop publishing to that stream. Wait for the [internal reset and evaluation slack](https://docs.oracle.com/en-us/iaas/Content/Monitoring/Concepts/monitoringoverview.htm). A below-threshold value tests normal recovery instead. Confirm an actual OK_TO_FIRING and RESET in the mailbox with the same resourceId. Compare the timestamps and six dimensions against Monitoring. Check delivery failures and suppressions if the inbox is empty. Successful submission alone does not establish receipt.

## RESET and operational limits

- One alarm metadata entry per event. The Function checks the alarm ID and groups state by alarm, notification mode and stream key. See the [message schema](https://docs.oracle.com/en-us/iaas/Content/Monitoring/alarm-message-format.htm).
- Direct dimensions take priority. For a split stream with no dimensions, eligible RESET or FIRING_TO_OK messages reuse the last single firing row for up to 24 hours, clearly marked historical. Missing and grouped context never infer an identity. RESET does not establish incident resolution.
- The six fields are escaped for HTML. Treat previews, logs and email as sensitive. Review log verbosity before using real data.
- The current renderer uses separate preview and live state. Preview is the default when PILOT_PREVIEW is absent. Only 0 selects live delivery. Older versions shared state. Existing live keys are retained, so use a fresh event when upgrading.
- A conditional 120-second reservation limits overlapping sends. Failed or ambiguous attempts can delay a stream. If the provider accepted a message before the state write failed, a later retry can still duplicate it. See [failure handling and rollout gates](docs/readiness.md).
- New ORM configurations mask actor and source IP by default. This protects the generated HTML and new stored rows, not Audit, Monitoring dimensions, earlier state or the raw topic. Review migration, retention and subscriber permissions.
- Roll back by setting PILOT_PREVIEW to 1, disabling the pilot alarm, then disconnecting only the dedicated subscription. Confirm the original alert path still works. Review residual IAM grants, images, DNS and storage with their owners before cleanup.
