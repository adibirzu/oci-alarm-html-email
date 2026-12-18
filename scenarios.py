"""Simulate the supplied equality filters on synthetic Audit data, offline."""

from collections import Counter
from pathlib import Path
import re


def rules():
    return {
        path.stem: re.findall(r"Event = '([a-zA-Z]+)'", path.read_text())
        for path in sorted(Path(__file__).with_name("detections").glob("*.ocl"))
    }


def replay(name, records, group, run_minute, interval=5, offset=3):
    operations = {op.casefold() for op in rules()[name]}
    end = run_minute - offset
    return Counter(
        (r["Event"], r["actor"], r["origin"])
        for r in records
        if r["source"] == "OCI Audit Logs"
        and r["group"] == group
        and end - interval <= r["minute"] < end
        and r["Event"].casefold() in operations
    )


if __name__ == "__main__":
    for name, events in rules().items():
        rows = [
            dict(
                source="OCI Audit Logs",
                group="lab",
                Event=events[0],
                actor="Demo",
                origin=origin,
                minute=minute,
            )
            for origin, minute in [("A", 44), ("A", 45), ("B", 46), ("A", 48)]
        ]
        for run in (50, 55, 60):
            matches = replay(name, rows, "lab", run)
            print(
                name,
                events[0],
                run,
                "matches",
                sum(matches.values()),
                "streams",
                len(matches),
            )
