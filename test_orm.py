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
                "build.tf",
                "variables.tf",
                "versions.tf",
                "schema.yaml",
            }
            self.assertEqual(sorted(archive.namelist()), sorted(files))
            for name in files:
                self.assertEqual(archive.read(name), (root / "orm" / name).read_bytes())
