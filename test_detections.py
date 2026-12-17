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
