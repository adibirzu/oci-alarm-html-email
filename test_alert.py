import unittest

from function.func import email_request, process

row = dict(
    Event="updateuser",
    resourceId="scheduled-task-example-001",
    User_Name="ExampleUser",
    Source_IP="example-source",
    savedSearch="Administrative API Changes",
    savedSearchId="saved-search-example-001",
)


def event(kind="OK_TO_FIRING", rows=None, t=1796112000000):
    return dict(
        type=kind,
        severity="CRITICAL",
        dedupekey="stream-a",
        timestampEpochMillis=t,
        alarmMetaData=[
            dict(
                id="demo",
                status="FIRING" if kind == "OK_TO_FIRING" else "OK",
                notificationType="Split messages per metric stream",
                dimensions=[row] if rows is None else rows,
            )
        ],
    )


fire = event()
reset = event("RESET", [], 1796112300000)


class Tests(unittest.TestCase):
    def test_restore(self):
        subject, body, state = process(fire, None)
        self.assertIn("ExampleUser", body)
        self.assertEqual(
            [body.index(">" + k + "<") for k in row],
            sorted(body.index(">" + k + "<") for k in row),
        )
        subject, body, closed = process(reset, state)
        self.assertIn("Historical", body)
        self.assertIn("ExampleUser", body)
        self.assertFalse(closed["rows"])
        self.assertIsNone(process(reset, closed))
        self.assertIsNone(process(fire, closed))

    def test_unknown(self):
        self.assertIn("unavailable", process(reset, None)[1])

    def test_group(self):
        x = event(rows=[row, dict(row, Event="<script>")])
        x["alarmMetaData"][0]["notificationType"] = (
            "Grouped messages across metric streams"
        )
        _, html, state = process(x, None)
        self.assertIn("&lt;script&gt;", html)
        self.assertFalse(state["rows"])

    def test_expiry(self):
        self.assertIn(
            "unavailable",
            process(event("RESET", [], 1796212300000), process(fire, None)[2])[1],
        )

    def test_direct(self):
        self.assertIn("ExampleUser", process(event("RESET", [row]), None)[1])

    def test_sdk(self):
        req = email_request(
            "a@example.org", "b@example.org", "demo", "Test", "<p>test</p>"
        )
        self.assertEqual(req.recipients.to[0].email, "b@example.org")


if __name__ == "__main__":
    unittest.main()
