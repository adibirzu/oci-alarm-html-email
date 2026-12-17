import hashlib
import json
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from string import Template

import oci
from oci.email_data_plane import EmailDPClient, models

FIELDS = "Event resourceId User_Name Source_IP savedSearch savedSearchId".split()
TEMPLATE = Template(Path(__file__).with_name("email.html").read_text())


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )


def key(event):
    (alarm,) = event["alarmMetaData"]
    stream = event.get("dedupeKey") or event.get("dedupekey")
    if not stream or not alarm["id"]:
        raise ValueError("Missing correlation key")
    return hashlib.sha256(
        json.dumps(
            [
                alarm["id"],
                stream,
                (
                    event.get("notificationType")
                    or alarm.get("notificationType")
                    or "unknown"
                ).strip(),
            ]
        ).encode()
    ).hexdigest()


def process(event, previous):
    (alarm,) = event["alarmMetaData"]
    t = int(event["timestampEpochMillis"])
    kind, severity, status = event["type"], event["severity"], alarm["status"]
    if not all(
        s.isascii() and s.replace("_", "").isalnum() for s in (kind, severity, status)
    ):
        raise ValueError("Invalid notification labels")
    if previous and previous["time"] >= t:
        return None
    split = (
        event.get("notificationType") or alarm.get("notificationType") or "unknown"
    ).strip() == "Split messages per metric stream"
    active = status == "FIRING" and kind != "RESET"
    rows = [
        {k: str(r.get(k) or "—") for k in FIELDS} for r in alarm.get("dimensions") or []
    ]
    state = dict(time=t, rows=rows if active and split and len(rows) == 1 else [])
    note = "Dimensions supplied by Monitoring."
    if not rows:
        note = "Investigation context unavailable. Check alarm history and source logs."
        if (
            split
            and kind in ("RESET", "FIRING_TO_OK")
            and previous
            and previous["rows"]
            and t - previous["time"] <= 86400000
        ):
            rows = previous["rows"]
            note = "Historical context from FIRING at " + utc(previous["time"]) + "."
    if kind == "RESET":
        note += " RESET does not confirm incident resolution."
    if alarm.get("totalMetricsFiring", 0) > len(alarm.get("dimensions") or []):
        note += " Some firing streams lack dimensions in this message."
    headers = "".join(
        f'<th scope="col" style="padding:10px 3px;overflow-wrap:anywhere">{k}</th>'
        for k in FIELDS
    )
    cells = "".join(
        "<tr>"
        + "".join(
            f'<td style="padding:12px 6px;border:1px solid #ccd5d5;word-break:break-all;vertical-align:top">{escape(r[k])}</td>'
            for k in FIELDS
        )
        + "</tr>"
        for r in rows
    )
    html = TEMPLATE.substitute(
        kind=kind,
        severity=severity,
        status=status,
        time=utc(t),
        color="#a33620" if active else "#465769",
        note=note,
        headers=headers,
        rows=cells
        or '<tr><td colspan="6" style="padding:14px">No dimensions available</td></tr>',
    )
    return f"OCI Monitoring | {kind} | {severity}", html, state


def email_request(sender, recipient, compartment, subject, html):
    return models.SubmitEmailDetails(
        sender=models.Sender(
            sender_address=models.EmailAddress(email=sender), compartment_id=compartment
        ),
        recipients=models.Recipients(to=[models.EmailAddress(email=recipient)]),
        subject=subject,
        body_html=html,
    )


def handler(ctx, data=None):
    event = json.loads(data.getvalue())
    if isinstance(event.get("Message"), str):
        event = json.loads(event["Message"])
    (alarm,) = event["alarmMetaData"]
    env = os.environ
    if alarm["id"] != env["ALARM_ID"]:
        raise ValueError("Unexpected alarm")
    signer = oci.auth.signers.get_resource_principals_signer()
    store = oci.object_storage.ObjectStorageClient({}, signer=signer)
    path = (env["STATE_NAMESPACE"], env["STATE_BUCKET"], key(event))
    try:
        obj = store.get_object(*path)
        previous = json.loads(obj.data.content)
        guard = {"if_match": obj.headers["etag"]}
    except oci.exceptions.ServiceError as exc:
        if exc.status != 404 or exc.code != "ObjectNotFound":
            raise
        previous = None
        guard = {"if_none_match": "*"}
    result = process(event, previous)
    if not result:
        return "duplicate-or-stale"
    subject, html, state = result
    if env.get("PILOT_PREVIEW") == "1":
        preview = f"preview/{key(event)}/{state['time']}.html"
        store.put_object(
            path[0],
            path[1],
            preview,
            html.encode(),
            content_type="text/html; charset=utf-8",
        )
        store.put_object(*path, json.dumps(state).encode(), **guard)
        return "preview-stored"
    req = email_request(
        env["FROM_EMAIL"], env["TO_EMAIL"], env["SENDER_COMPARTMENT"], subject, html
    )
    EmailDPClient({}, signer=signer).submit_email(req)
    store.put_object(*path, json.dumps(state).encode(), **guard)
    return "submitted"
