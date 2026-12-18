# OCI Console evidence for the hardened alert path

These cropped Console captures show the configuration used for the [18 December test](evidence.md). Identifiers, account details and private endpoints are excluded. [Configuration steps](continuous.md) · [IAM](../orm/IAM.md)

## Resource Manager and the native build

I checked the Apply job before opening the build. The later Plan came from restoring the public stack files after the description change. The build stages show when the image was published.

![Stack information and Terraform version](console/stack.jpg)

![Successful Apply followed by a verification Plan](console/jobs.jpg)

![DevOps build and image publication](console/build.jpg)

![Private Container Registry repository](console/registry.jpg)

## IAM scope

These are the four policy descriptions. To check the actual permissions, compare the policy statements with the [IAM guide](https://github.com/adibirzu/oci-alarm-html-email/blob/main/orm/IAM.md). A description alone cannot prove the scope of a grant.

![Connector access](console/audit.jpg)

![Scheduled task access](console/query.jpg)

![Build access](console/builder.jpg)

![Function access](console/renderer.jpg)

## Connector Hub and Log Analytics

I followed the UpdatePolicy filter to the target log group. The saved search lists its associated rule. The task shows the metric name and five-minute interval. Its last and next runs reflect the time I took the screenshot.

![Audit source, filter conditions and target](console/connector.jpg)

![Saved search with a successful rule targeting Monitoring](console/search.jpg)

![Recurring search and metric extraction](console/task.jpg)

## Function runtime and state

I compared the deployed settings with the stack inputs. Live mode uses PILOT_PREVIEW set to 0. Both masking flags are 1. The underlying logs, metric dimensions and state bucket still require access controls.

![Runtime memory and synchronous timeout](console/runtime.jpg)

![Resource identifier masking](console/masks.jpg)

![User and source address masking](console/identity.jpg)

![Live submission enabled](console/live.jpg)

![State bucket with private visibility](console/bucket.jpg)

## Notifications and Email Delivery

The Console showed an active subscription with “No function found” in the Endpoint column. I checked the alarm destination through the Notifications API. The subscription endpoint matched the active Function OCID.

![Active Function subscription and unresolved Console label](console/subscription.jpg)

![Email domain and DKIM signing both active](console/domain.jpg)

![Approved sender entry with address and domain removed](console/sender.jpg)

## Monitoring and alarm history

The chart covers 07:45 to 08:30 UTC on 18 December. The transition rows show 07:55 and 08:09. Those times match the evaluation timestamps in the email bodies. The mailbox received the messages later.

![Five-minute sum, one-minute trigger delay and split RAW messages](console/alarm.jpg)

![Alarm data for the real policy update](console/history.jpg)

![Firing and Reset evaluation times in UTC](console/transitions.jpg)
