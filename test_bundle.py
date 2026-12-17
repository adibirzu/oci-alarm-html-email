from pathlib import Path
import tempfile
import unittest
import zipfile


class SourceBundle(unittest.TestCase):
    def test_exact_build_inputs(self):
        from package_source import package

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "source.zip"
            package(out)
            with zipfile.ZipFile(out) as z:
                self.assertEqual(
                    set(z.namelist()),
                    {
                        "build_spec.yaml",
                        "function/Dockerfile",
                        "function/requirements.txt",
                        "function/func.py",
                        "function/presentation.py",
                        "function/email.html",
                    },
                )
                for f in z.namelist():
                    self.assertEqual(z.read(f), Path(f).read_bytes())
