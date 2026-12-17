# Administrative API changes in OCI Log Analytics

## Run the demo locally

From the extracted project folder, use Python 3.12 in a virtual environment. The demo and tests use no OCI credentials. They send no mail.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r function/requirements.txt
python -m unittest -v
python preview.py output
```

Open **output/index.html** in a browser. The four generated cases represent one five-minute window of synthetic, already parsed records. Open the .eml files to inspect offline mail samples. Generated HTML files are for local review.

| Case | What to check |
|---|---|
| FIRING | Three UpdateUser records share the same actor and source. One table row represents three matches. |
| Grouped | A separate restart appears alongside the identity change. No count is attributed to either actor. |
| RESET | Without current dimensions, one recent split row is explicitly historical. A duplicate RESET is suppressed. |
| No context | With no eligible state, the table contains no inferred identity. |

The simulator filters out a read-only API call and a non-Audit source. It models the aggregation using Python. It does not run an OCL engine. The existing handler tests use mocked storage and email clients.

## Connect a nonproduction detection

1. Verify the correct Audit log group and time range in Log Explorer. Open an actual event and check that Event, User Name and Source IP are populated. For differently parsed data, substitute verified fields in administrative-api.ocl and set the FIELD_ALIASES JSON variable. Check case sensitivity against live values.
2. Run administrative-api.ocl manually. The broad prefix filter is a discovery example. The explicit RestartContainerInstance clause extends it. Limit services and operations to the approved scope before enabling a rule. Review begin and end records. A count of log records can exceed the number of distinct API requests.
3. Save the working search. Create a Scheduled Search Detection Rule in Log Analytics Administration. Select that saved search, five-minute frequency, Monitoring destination, dedicated compartment, custom namespace and AdminChanges metric. Check the last successful execution and inspect actual dimensions and numeric values in Metric Explorer.
4. For positive counts, test AdminChanges[5m].sum() > 0 in the corresponding namespace with a dedicated topic and split RAW notifications. Review ingestion lag, repeated windows, duplicate records and the acceptable threshold. Avoid production routing during tests.
5. Follow README.md for the Function, IAM and state bucket. Deploy the entire function folder including presentation.py. Set COUNT_QUERY to the exact key observed inside metricValues only if it represents a count. Unset it for other metrics. Set LOG_EXPLORER_URL to a reviewed, non-secret https://cloud.oracle.com/ Console link. The button is absent by default. No alert-supplied URLs become links.
6. Start with preview mode. Trigger an approved event and use a new stream after switching to live delivery. Verify the six fields against raw dimensions. The scheduled task resourceId may differ from the affected Audit resource. Missing fields remain dashes. Compare the alarm change, Function logs, and actual inbox message. Check RESET separately from FIRING_TO_OK.
7. Preserve the original alert route until the pilot is accepted. Disable the test schedule and alarm when done and apply the approved retention policy. Review alarm dimensions for identity and address exposure before storing them in Monitoring.

## Acceptance evidence

Record the source time, search output, successful scheduled execution, metric point, alarm transition, subscription state, Function result and mailbox receipt separately. Check both desktop and mobile clients. An empty result, a preview or a successful deployment cannot prove a working detection.
