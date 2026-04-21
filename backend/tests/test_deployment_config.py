import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


class DeploymentConfigTests(unittest.TestCase):
    def test_render_worker_declares_worker_service_type(self):
        render_yaml = (REPO_ROOT / "render.yaml").read_text(encoding="utf-8")
        worker_section = render_yaml.split("name: clipforge-worker", 1)[1].split(
            "name: clipforge-frontend", 1
        )[0]

        self.assertIn("key: SERVICE_TYPE", worker_section)
        self.assertIn("value: worker", worker_section)
        self.assertIn("key: CELERY_CONCURRENCY", worker_section)

    def test_render_frontend_uses_same_origin_proxy(self):
        render_yaml = (REPO_ROOT / "render.yaml").read_text(encoding="utf-8")
        frontend_section = render_yaml.split("name: clipforge-frontend", 1)[1].split(
            "type: keyvalue", 1
        )[0]

        self.assertIn("key: NEXT_PUBLIC_API_URL", frontend_section)
        self.assertIn("value: /api", frontend_section)
        self.assertIn("key: INTERNAL_API_URL", frontend_section)


if __name__ == "__main__":
    unittest.main()
