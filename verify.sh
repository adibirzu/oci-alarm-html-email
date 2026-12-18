#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover
ruff check .
terraform fmt -check orm
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
unzip -q dist/oci-alert-orm.zip -d "$scratch"
(cd "$scratch" && terraform init -input=false -backend=false -no-color && terraform validate -no-color)
pip-audit -r function/requirements.txt --progress-spinner off
gitleaks dir --no-banner --redact --max-archive-depth 2 .
