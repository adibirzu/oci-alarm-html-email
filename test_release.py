from pathlib import Path
import tempfile
from zipfile import ZipFile
import unittest
from package_source import package


class Release(unittest.TestCase):
    def test_downloadable_source_matches_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "build.zip"
            package(out)
            with (
                ZipFile(out) as expected,
                ZipFile("dist/oci-devops-source.zip") as actual,
            ):
                self.assertEqual(expected.namelist(), actual.namelist())
                for name in expected.namelist():
                    self.assertEqual(expected.read(name), actual.read(name))

    def test_delivery_checks(self):
        checks = Path("verify.sh").read_text()
        for gate in [
            "unittest discover",
            "terraform validate",
            "pip-audit",
            "gitleaks",
            "ruff check",
        ]:
            self.assertIn(gate, checks)
        self.assertIn("verify.sh", Path(".github/workflows/verify.yml").read_text())
