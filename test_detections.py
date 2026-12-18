from pathlib import Path
import unittest


class SecurityDetections(unittest.TestCase):
    def test_scoped_audit_examples(self):
        for case, event in [
            ("privilege", "CreatePolicy"),
            ("credentials", "CreateAuthToken"),
            ("audit-controls", "DeleteLog"),
        ]:
            query = Path("detections", case + ".ocl").read_text()
            self.assertIn("'Log Group' = '<AUDIT_GROUP>'", query)
            self.assertIn("'Log Source' = 'OCI Audit Logs'", query)
            self.assertIn("Event = '" + event + "'", query)
            self.assertIn(
                "stats count as Matches by 'User Name', Event, 'Source IP'", query
            )

    def test_scenario_replay(self):
        from scenarios import replay, rules

        cases = {
            "privilege": "AddUserToGroup",
            "credentials": "UploadApiKey",
            "audit-controls": "DeleteServiceConnector",
            "network": "UpdateSecurityList",
            "storage": "CreatePreauthenticatedRequest",
            "restart": "RestartContainerInstance",
        }
        self.assertEqual(set(rules()), set(cases))
        for name, operation in cases.items():
            batch = [
                dict(
                    source="OCI Audit Logs",
                    group="lab",
                    Event=operation,
                    actor="Analyst",
                    origin="A",
                    minute=minute,
                )
                for minute in [41, 42, 44, 46, 47]
            ]
            batch += [
                dict(batch[1], origin="B"),
                dict(batch[1], group="other"),
                dict(batch[1], source="unrelated"),
                dict(batch[1], Event="GetUser"),
            ]
            self.assertEqual(
                replay(name, batch, "lab", 50),
                {(operation, "Analyst", "A"): 3, (operation, "Analyst", "B"): 1},
            )
            self.assertEqual(
                replay(name, batch, "lab", 55), {(operation, "Analyst", "A"): 1}
            )
            self.assertEqual(replay(name, batch, "lab", 60), {})

    def test_all_examples_are_scoped(self):
        for file in Path("detections").glob("*.ocl"):
            query = file.read_text()
            self.assertIn("'Log Group' = '<AUDIT_GROUP>'", query)
            self.assertIn("'Log Source' = 'OCI Audit Logs'", query)
            self.assertTrue(
                query.strip().endswith(
                    "| stats count as Matches by 'User Name', Event, 'Source IP'"
                )
            )
