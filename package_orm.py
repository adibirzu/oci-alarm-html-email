"""Reproduce the Resource Manager archive from an explicit allowlist."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
FILES = ("IAM.md", "README.md", "audit.tf", "build.tf", "main.tf",
         "schema.yaml", "variables.tf", "versions.tf")

if __name__ == "__main__":
    with ZipFile(ROOT / "dist/oci-alert-orm.zip", "w") as archive:
        for name in FILES:
            archive.writestr(ZipInfo(name), (ROOT / "orm" / name).read_bytes(),
                             compress_type=ZIP_DEFLATED)
