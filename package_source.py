"""Package the minimal OCI DevOps source tree without credentials or local artifacts."""

from pathlib import Path
import zipfile


def package(out):
    root = Path(__file__).resolve().parent
    with zipfile.ZipFile(out, "w") as archive:
        for name in (
            "build_spec.yaml",
            "function/Dockerfile",
            "function/requirements.txt",
            "function/func.py",
            "function/presentation.py",
            "function/email.html",
        ):
            archive.writestr(
                zipfile.ZipInfo(name),
                (root / name).read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
            )


if __name__ == "__main__":
    package(Path("dist") / "oci-devops-source.zip")
