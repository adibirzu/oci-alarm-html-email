import hashlib
import json
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from string import Template
from time import time

if __package__:
    from .presentation import details, normalize, suffix, console_action
else:
    from presentation import details, normalize, suffix, console_action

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
    if (
        event.get("dedupeKey")
        and event.get("dedupekey")
        and event["dedupeKey"] != event["dedupekey"]
    ):
        raise ValueError("Conflicting correlation keys")
    if not isinstance(stream, str) or not stream.strip() or not alarm["id"]:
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
    rows = [normalize(r, FIELDS) for r in alarm.get("dimensions") or []]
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
            rows = [normalize(r, FIELDS) for r in previous["rows"]]
            note = "Historical context from FIRING at " + utc(previous["time"]) + "."
    if kind == "RESET":
        note += " RESET does not confirm incident resolution."
    if alarm.get("totalMetricsFiring", 0) > len(alarm.get("dimensions") or []):
        note += " Some firing streams lack dimensions in this message."
    headers = "".join(
        f'<th scope="col" style="padding:12px 6px;overflow-wrap:anywhere;word-break:break-word">{k}</th>'
        for k in FIELDS
    )
    cells = "".join(
        "<tr>"
        + "".join(
            f'<td data-field="{k}" style="padding:12px 6px;line-height:1.45;border:1px solid #d7e2e7;overflow-wrap:anywhere;word-wrap:break-word;vertical-align:top">{escape(r[k])}</td>'
            for k in FIELDS
        )
        + "</tr>"
        for r in rows
    )
    prefix = os.getenv("SUBJECT_PREFIX") or "OCI Monitoring"
    if len(prefix) > 64 or not prefix.isprintable():
        raise ValueError("Invalid subject prefix")
    html = TEMPLATE.substitute(
        team=escape(os.getenv("TEAM_NAME") or "SOC"),
        kind=kind,
        severity=severity,
        status=status,
        time=utc(t),
        **details(alarm, rows, active, bool(rows and not alarm.get("dimensions"))),
        note=note,
        action=console_action(),
        headers=headers,
        rows=cells
        or '<tr><td colspan="6" style="padding:14px">No dimensions available</td></tr>',
    )
    return f"{prefix} | {kind} | {severity}" + suffix(rows), html, state


def email_request(sender, recipient, compartment, subject, html):
    return models.SubmitEmailDetails(
        sender=models.Sender(
            sender_address=models.EmailAddress(email=sender), compartment_id=compartment
        ),
        recipients=models.Recipients(to=[models.EmailAddress(email=recipient)]),
        subject=subject,
        body_html=html,
    )


def allowed_alarm(alarm_id):
    return bool(alarm_id) and alarm_id in (
        os.environ["ALARM_ID"],
        os.getenv("ANALYTICS_ALARM_ID"),
    )


def handler(ctx, data=None):
    mode = os.getenv("PILOT_PREVIEW", "1")
    if mode not in ("0", "1"):
        raise ValueError("Invalid PILOT_PREVIEW")
    for setting in ("MASK_IDENTITY", "MASK_RESOURCE_IDS"):
        if os.getenv(setting, "0") not in ("0", "1"):
            raise ValueError("Invalid masking setting")
    raw = data.getvalue()
    if len(raw) > 1024 * 1024:
        raise ValueError("Alarm payload too large")
    event = json.loads(raw)
    if isinstance(event.get("Message"), str):
        event = json.loads(event["Message"])
    (alarm,) = event["alarmMetaData"]
    env = os.environ
    if not allowed_alarm(alarm["id"]):
        raise ValueError("Unexpected alarm")
    signer = oci.auth.signers.get_resource_principals_signer()
    store = oci.object_storage.ObjectStorageClient({}, signer=signer)
    stream = key(event)
    state_key = "preview-state/" + stream if mode == "1" else stream
    path = (env["STATE_NAMESPACE"], env["STATE_BUCKET"], state_key)
    try:
        obj = store.get_object(*path)
        previous = json.loads(obj.data.content)
        guard = {"if_match": obj.headers["etag"]}
    except oci.exceptions.ServiceError as exc:
        if exc.status != 404 or exc.code != "ObjectNotFound":
            raise
        previous = None
        guard = {"if_none_match": "*"}
    if previous and "pending_until" in previous:
        if previous["pending_until"] > time():
            raise RuntimeError("Delivery pending for this stream")
        previous = previous["committed"]
    result = process(event, previous)
    if not result:
        return "duplicate-or-stale"
    subject, html, state = result
    if mode == "1":
        preview = f"preview/{stream}/{state['time']}.html"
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
    client = EmailDPClient({}, signer=signer)
    if previous:
        previous = {
            "time": previous["time"],
            "rows": [normalize(r, FIELDS) for r in previous["rows"]],
        }
    reservation = {"pending_until": time() + 120, "committed": previous}
    claim = store.put_object(*path, json.dumps(reservation).encode(), **guard)
    version = claim.headers["etag"]
    client.submit_email(req, retry_strategy=oci.retry.NoneRetryStrategy())
    store.put_object(*path, json.dumps(state).encode(), if_match=version)
    return "submitted"
