import unittest
from pathlib import Path


class Stack(unittest.TestCase):
    def test_generic(self):
        root = Path(__file__).parent / "orm"
        code = (root / "main.tf").read_text()
        for name in [
            "oci_functions_function",
            "oci_ons_subscription",
            "oci_monitoring_alarm",
            "oci_log_analytics_namespace_scheduled_task",
            "oci_objectstorage_bucket",
        ]:
            self.assertIn('resource "' + name + '"', code)
        for key in [
            "TEAM_NAME",
            "COUNT_QUERY",
            "ALARM_ID",
            "FIELD_ALIASES",
            "MASK_RESOURCE_IDS",
            "PLAYBOOK_TEXT",
            "LOG_EXPLORER_URL",
            "SUBJECT_PREFIX",
        ]:
            self.assertIn(key, code)
        self.assertNotIn("ocid1.", code)
        self.assertNotIn("local-exec", code)

    def test_deploy_package(self):
        import zipfile

        root = Path(__file__).parent
        package = "dist/oci-alert-orm.zip"
        self.assertIn(
            "create?zipUrl=https://raw.githubusercontent.com/adibirzu/oci-alarm-html-email/main/"
            + package,
            (root / "README.md").read_text(),
        )
        with zipfile.ZipFile(root / package) as archive:
            files = {
                "README.md",
                "IAM.md",
                "main.tf",
                "audit.tf",
                "build.tf",
                "variables.tf",
                "versions.tf",
                "schema.yaml",
            }
            self.assertEqual(sorted(archive.namelist()), sorted(files))
            for name in files:
                self.assertEqual(archive.read(name), (root / "orm" / name).read_bytes())

    def test_scoped_audit(self):
        root = Path(__file__).parent
        audit = (root / "orm/audit.tf").read_text()
        for value in ("_Audit", "data.eventName = 'UpdatePolicy'", "data.resourceId = ",
                      "oci_identity_policy.renderer[0].id", "var.repeat_count == -1",
                      "target.loganalytics-log-group.id", "oci_sch_service_connector.audit[0].id",
                      "oci_log_analytics_namespace_scheduled_task.search[0].scheduled_task_id"):
            self.assertIn(value, audit)
        self.assertNotIn("manage all-resources", audit)
        readme = (root / "README.md").read_text().split("[![Deploy")[0]
        self.assertIn("not an official Oracle product", readme)
        self.assertIn("not intended for production use", readme)

    def test_pilot_artifacts(self):
        import json
        root = Path(__file__).parent
        for name in ("architecture", "workflow"):
            source = root / "docs" / (name + ".excalidraw")
            doc = json.loads(source.read_text())
            self.assertEqual(doc["type"], "excalidraw")
            self.assertTrue(doc["files"])
            ids = [e["id"] for e in doc["elements"]]
            self.assertEqual(len(ids), len(set(ids)))
            for e in doc["elements"]:
                if e["type"] == "image":
                    self.assertIn(e["fileId"], doc["files"])
            self.assertTrue(source.with_suffix(".png").read_bytes().startswith(b"\x89PNG"))

    def test_continuous_opt_in(self):
        import re
        root = Path(__file__).parent / "orm"
        audit = (root / "audit.tf").read_text()
        self.assertRegex(audit, r'variable "continuous_audit"\s*\{[^}]*default\s*=\s*false')
        self.assertEqual(len(re.findall(r"count\s*= var.continuous_audit \? 1 : 0", audit)), 3)
        self.assertNotIn("search[0].id", (root / "main.tf").read_text())
        self.assertIn("log_group_id   = \"_Audit\"", audit)
