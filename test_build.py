import unittest
from pathlib import Path


class Build(unittest.TestCase):
    def test_build(self):
        stack = Path("orm/build.tf").read_text()
        for item in (
            "oci_devops_build_run",
            "oci_devops_build_pipeline_stage",
            "oci_artifacts_container_repository",
            "request.principal.id",
            "target.repo.name",
            "read devops-deploy-artifact",
            "commit_hash",
            "oci_artifacts_container_images",
        ):
            self.assertIn(item, stack)
        self.assertNotIn("is_immutable", stack)
        self.assertIn("Build the reviewed Function source", stack)
        self.assertEqual(
            stack.count(
                'trimprefix(data.oci_devops_repository.source[each.key].default_branch, "refs/heads/")'
            ),
            2,
        )
        self.assertIn("local.function_image", Path("orm/main.tf").read_text())
        self.assertIn("PYTHONPATH", Path("orm/main.tf").read_text())
        self.assertIn("docker build", Path("build_spec.yaml").read_text())
        self.assertIn("presentation.py", Path("function/Dockerfile").read_text())
        self.assertNotIn("github_token", stack.lower())
