import importlib
import os
import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


class ConfigValidationTests(unittest.TestCase):
    def tearDown(self):
        for key in [
            "AI_PROVIDER",
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "ASSEMBLYAI_API_KEY",
            "STORAGE_TYPE",
            "R2_ACCOUNT_ID",
            "R2_ACCESS_KEY_ID",
            "R2_SECRET_ACCESS_KEY",
            "R2_BUCKET",
            "R2_PUBLIC_URL",
            "ALLOWED_ORIGINS",
        ]:
            os.environ.pop(key, None)
        sys.modules.pop("config", None)

    def load_config(self):
        sys.modules.pop("config", None)
        return importlib.import_module("config")

    def test_openai_provider_requires_openai_key(self):
        os.environ["AI_PROVIDER"] = "openai"
        os.environ["OPENAI_API_KEY"] = ""
        os.environ["ASSEMBLYAI_API_KEY"] = "assemblyai-key"

        config = self.load_config()

        with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
            config.settings.validate_runtime()

    def test_r2_storage_rejects_placeholder_public_url(self):
        os.environ["AI_PROVIDER"] = "openai"
        os.environ["OPENAI_API_KEY"] = "openai-key"
        os.environ["ASSEMBLYAI_API_KEY"] = "assemblyai-key"
        os.environ["STORAGE_TYPE"] = "r2"
        os.environ["R2_ACCOUNT_ID"] = "account"
        os.environ["R2_ACCESS_KEY_ID"] = "access"
        os.environ["R2_SECRET_ACCESS_KEY"] = "secret"
        os.environ["R2_BUCKET"] = "bucket"
        os.environ["R2_PUBLIC_URL"] = "https://pub-xxx.r2.dev"

        config = self.load_config()

        with self.assertRaisesRegex(ValueError, "R2_PUBLIC_URL"):
            config.settings.validate_runtime()

    def test_allowed_origins_parses_comma_separated_values(self):
        os.environ["ALLOWED_ORIGINS"] = "https://app.example.com, http://localhost:3000"

        config = self.load_config()

        self.assertEqual(
            config.settings.allowed_origins_list(),
            ["https://app.example.com", "http://localhost:3000"],
        )


if __name__ == "__main__":
    unittest.main()
