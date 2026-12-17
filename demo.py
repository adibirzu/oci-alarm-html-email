"""Local simulation only. No credentials, publishing or email required."""

import argparse
import os
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from function.func import process

verbs = ("Create", "Update", "Delete", "Change", "Set", "Attach", "Detach")
source = "OCI Audit Logs"
base = {
    "source": source,
    "Event": "UpdateUser",
    "User Name": "ExampleUser",
    "Source IP": "source-A",
}
samples = [base.copy() for _ in range(3)] + [
    dict(
        base,
        Event="RestartContainerInstance",
        **{"User Name": "ExampleOps", "Source IP": "source-B"},
    ),
    dict(base, Event="GetUser"),
    dict(base, source="VCN Flow"),
]
query = "AdminChanges[5m].sum()"


def detect(records):
    """One already bounded five-minute batch, using parsed Log Analytics fields."""
    return Counter(
        (r["Event"], r["User Name"], r["Source IP"])
        for r in records
        if r["source"] == source
        and (
            r["Event"].lower().startswith(tuple(v.lower() for v in verbs))
            or r["Event"].lower() == "restartcontainerinstance"
        )
    )


def mail_file(subject, body):
    from email.message import EmailMessage
    from email.policy import SMTP

    msg = EmailMessage(policy=SMTP)
    msg["From"] = "SOC Demo <alerts@example.invalid>"
    msg["To"] = "Analyst <analyst@example.invalid>"
    msg["Subject"] = "[DEMO] " + subject
    msg.set_content(
        "Offline training sample. Open the HTML part to inspect the investigation table. "
        + subject
    )
    msg.add_alternative(body, subtype="html")
    return msg.as_bytes()


def generate(out, records=samples):
    out.mkdir(exist_ok=True, parents=True)
    groups = detect(records)
    rows = [
        dict(
            Event=e,
            User_Name=u,
            Source_IP=ip,
            resourceId="scheduled-task-demo",
            savedSearch="Administrative API changes",
            savedSearchId="search-demo-01",
        )
        for e, u, ip in groups
    ]
    start = 1796112000000

    def payload(kind, dims, values, offset=0, grouped=False):
        alarm = dict(
            id="demo",
            dimensions=dims,
            status="FIRING" if kind == "OK_TO_FIRING" else "OK",
            metricValues=[{query: v} for v in values],
        )
        return dict(
            type=kind,
            alarmMetaData=[alarm],
            timestampEpochMillis=start + offset,
            severity="WARNING",
            dedupeKey="demo-group" if grouped else "demo-stream",
            notificationType="Grouped messages across metric streams"
            if grouped
            else "Split messages per metric stream",
        )

    def save(label, e, state=None):
        subject, body, new = process(e, state)
        body = body.replace("SOC &nbsp; /", "DEMO &nbsp; /")
        (out / (label + ".html")).write_text(body, encoding="utf-8")
        (out / (label + ".eml")).write_bytes(mail_file(subject, body))
        return new

    with patch.dict(os.environ, {"COUNT_QUERY": query}):
        values = list(groups.values())
        if not values:
            return []
        state = save("firing", payload("OK_TO_FIRING", rows[:1], values[:1]))
        save("grouped", payload("OK_TO_FIRING", rows, values, grouped=True))
        reset = payload("RESET", [], [], 600000)
        closed = save("reset", reset, state)
        save("missing", reset)
        assert process(reset, closed) is None
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print("Detected groups:", len(generate(args.output)))
