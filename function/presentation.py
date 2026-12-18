import os
import json
from html import escape


def normalize(row, fields):
    aliases = {"User_Name": "User Name", "Source_IP": "Source IP", "Event": "eventName"}
    extra = json.loads(os.getenv("FIELD_ALIASES") or "{}")
    if not isinstance(extra, dict) or any(
        k not in fields or not isinstance(v, str) for k, v in extra.items()
    ):
        raise ValueError("Invalid field aliases")
    aliases.update(extra)
    result = {k: str(row.get(k) or row.get(aliases.get(k, k)) or "—") for k in fields}
    if os.getenv("MASK_RESOURCE_IDS") == "1":
        for k in ("resourceId", "savedSearchId"):
            if result[k].startswith("ocid1."):
                result[k] = "Masked"
    if os.getenv("MASK_IDENTITY") == "1":
        for k in ("User_Name", "Source_IP"):
            if result[k] != "—":
                result[k] = "Masked"
    return result


def details(alarm, rows, active, historical):
    names = {r["savedSearch"] for r in rows}
    title = (
        next(iter(names))
        if len(names) == 1 and "—" not in names
        else "OCI alarm investigation"
    )
    events = {r["Event"].lower() for r in rows}
    if events == {"restartcontainerinstance"}:
        steps = "Match the target and caller in OCI Audit. Check the restart work request and confirm the container returned to ACTIVE."
    elif events and all("user" in e or "policy" in e or "group" in e for e in events):
        steps = "Verify the identity change against the approved request. Compare the caller, source and target with OCI Audit before escalating."
    else:
        steps = "Open the corresponding search in Log Analytics. Compare each operation, caller and target with the approved change record."
    if os.getenv("PLAYBOOK_TEXT"):
        steps = escape(os.environ["PLAYBOOK_TEXT"])
    if not rows:
        steps = "Open alarm history to identify the stream. Check detection execution and metric publication before assigning an actor."
    elif not active:
        steps = (
            "Check the last successful scheduled run and confirm logs are still arriving. "
            + steps
        )
    missing = sum(v == "—" for r in rows for v in r.values())
    quality = (
        "A dash means the field was absent."
        if not rows
        else (
            "All six fields present in each row."
            if not missing
            else f"{missing} missing field{'s' if missing != 1 else ''} across the table. A dash marks each gap."
        )
    )
    context = (
        "No context"
        if not rows
        else "Historical row"
        if historical
        else "Current dimensions"
    )
    n = len(rows)
    summary = f"{n} investigation row{'s' if n != 1 else ''}"
    query = os.getenv("COUNT_QUERY")
    values = alarm.get("metricValues") or []
    if active and query and len(values) == n == 1 and isinstance(values[0], dict):
        count = values[0].get(query)
        if type(count) in (int, float) and 0 <= count < 10**12 and int(count) == count:
            summary = f"{int(count)} match{'es' if count != 1 else ''} · " + summary
    color, accent, tint = (
        ("#923610", "#ff9058", "#fff1e7")
        if active
        else ("#11645c", "#58d5c0", "#e1f6ef")
    )
    return dict(
        title=escape(title),
        context=context,
        summary=summary,
        quality=quality,
        steps=steps,
        color=color,
        accent=accent,
        tint=tint,
        origin="Saved search" if names - {"—"} else "Metric stream",
    )


def console_action():
    import re

    url = os.getenv("LOG_EXPLORER_URL", "")
    if not re.fullmatch(r"https://cloud\.oracle\.com/[A-Za-z0-9_.~%/?=&+#:-]+", url):
        return ""
    return (
        f'<br><br><a style="display:inline-block;background:#11645c;color:white;'
        f'padding:10px 16px;text-decoration:none;font:bold 14px Arial" href="{escape(url)}">'
        "Open Log Explorer &#8599;</a>"
    )


def suffix(rows):
    import re

    if len(rows) == 1 and re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_.-]{0,60}", rows[0]["Event"]
    ):
        return " | " + rows[0]["Event"]
    return ""
