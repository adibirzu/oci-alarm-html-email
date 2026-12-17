"""Publish one synthetic sample only after explicit opt-in."""

import argparse
from datetime import datetime, timezone
import oci


def sample(compartment, stream, now):
    models = oci.monitoring.models
    return models.PostMetricDataDetails(
        metric_data=[
            models.MetricDataDetails(
                compartment_id=compartment,
                namespace="soc_pilot",
                name="TableOnePilot",
                dimensions=dict(
                    Event="updateuser",
                    resourceId=stream,
                    User_Name="ExampleUser",
                    Source_IP="example-source",
                    savedSearch="Administrative API Changes",
                    savedSearchId="example-search",
                ),
                datapoints=[models.Datapoint(timestamp=now, value=1)],
            )
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("profile", "region", "compartment", "stream"):
        parser.add_argument("--" + arg, required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if not args.publish:
        parser.error("Pass --publish to post one metric and potentially trigger emails")
    cfg = oci.config.from_file(profile_name=args.profile)
    if cfg["region"] != args.region or args.region not in oci.regions.REGIONS:
        parser.error("Use a known region matching the profile")
    endpoint = oci.regions.endpoint_for("monitoring", region=args.region).replace(
        "https://telemetry.", "https://telemetry-ingestion."
    )
    client = oci.monitoring.MonitoringClient(cfg, service_endpoint=endpoint)
    result = client.post_metric_data(
        sample(args.compartment, args.stream, datetime.now(timezone.utc)),
        retry_strategy=oci.retry.NoneRetryStrategy(),
    )
    if result.data.failed_metrics_count:
        raise SystemExit("Metric rejected")
    print("Sample accepted. Check alarm history and the receiving inbox.")
