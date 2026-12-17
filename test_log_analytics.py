import unittest
from unittest.mock import patch
from function.func import process
from test_alert import event, row


class Analytics(unittest.TestCase):
    def test_guidance_and_safe_aliases(self):
        e = event(
            rows=[
                dict(
                    Event="UpdateUser",
                    **{"User Name": "test<actor>", "Source IP": "masked"},
                )
            ]
        )
        body = process(e, None)[1]
        self.assertIn("test&lt;actor&gt;", body)
        self.assertIn("identity", body)
        self.assertIn("3 missing fields", body)

    def test_metrics(self):
        e = event()
        e["alarmMetaData"][0]["metricValues"] = [{"AdminChanges[5m].sum()": 3}]
        with patch.dict("os.environ", {"COUNT_QUERY": "AdminChanges[5m].sum()"}):
            _, html, state = process(e, None)
            self.assertIn("3 matches", html)
            self.assertNotIn(
                "3 matches",
                process(event("RESET", [], e["timestampEpochMillis"] + 5000), state)[1],
            )
        self.assertNotIn("3 matches", process(e, None)[1])

    def test_restart(self):
        e = event(rows=[dict(row, Event="RestartContainerInstance")])
        self.assertIn("work request", process(e, None)[1])

    def test_history(self):
        state = process(event(), None)[2]
        self.assertIn(
            "Historical row",
            process(event("RESET", [], state["time"] + 5000), state)[1],
        )
        self.assertIn("No context", process(event("RESET", []), None)[1])

    def test_demo(self):
        from demo import detect, samples

        self.assertEqual(len(detect(samples)), 2)
        self.assertEqual(sum(detect(samples).values()), 4)
        self.assertFalse(detect([dict(samples[0], Event="GetUser")]))
        self.assertFalse(detect([dict(samples[0], source="VCN Flow")]))


class Replay(unittest.TestCase):
    def test_render(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from demo import generate

        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            self.assertEqual(len(generate(p)), 2)
            for name, content in [
                ("firing", "3 matches"),
                ("reset", "Historical row"),
                ("missing", "No dimensions available"),
                ("grouped", "RestartContainerInstance"),
            ]:
                html = (p / (name + ".html")).read_text()
                self.assertIn(content, html)
                self.assertEqual(html.count("<th "), 6)
                self.assertNotIn("<script", html)
            self.assertNotIn("ExampleUser", (p / "missing.html").read_text())


class Actions(unittest.TestCase):
    def test_console_link_and_subject(self):
        for link in (
            "https://cloud.oracle.com/loganalytics",
            "javascript:bad",
            "https://cloud.oracle.com.evil.org/",
            "https://attacker@cloud.oracle.com/",
        ):
            with patch.dict("os.environ", {"LOG_EXPLORER_URL": link}):
                subject, body, _ = process(event(), None)
                self.assertIn("updateuser", subject)
                self.assertEqual(
                    "Open Log Explorer" in body,
                    link == "https://cloud.oracle.com/loganalytics",
                )

    def test_untrusted_subject(self):
        subject, body, _ = process(
            event(rows=[dict(row, Event="bad\r\nBcc: bad", savedSearch="<script>")]),
            None,
        )
        self.assertNotIn("Bcc", subject)
        self.assertNotIn("<script>", body)


class MailFiles(unittest.TestCase):
    def test_email(self):
        from demo import mail_file
        from email.parser import BytesParser
        from email.policy import default

        subject, body, _ = process(event(), None)
        msg = BytesParser(policy=default).parsebytes(mail_file(subject, body))
        self.assertIn("DEMO", msg["Subject"])
        self.assertIn(
            "ExampleUser", msg.get_body(preferencelist=("html",)).get_content()
        )
        self.assertTrue(msg.get_body(preferencelist=("plain",)))


class ParsedFields(unittest.TestCase):
    def test_oci_normalization(self):
        from demo import detect, base

        self.assertEqual(
            len(
                detect(
                    [
                        dict(base, Event="restartcontainerinstance"),
                        dict(base, Event="updateuser"),
                    ]
                )
            ),
            2,
        )
