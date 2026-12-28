"""Offline configuration tests: all values are synthetic."""
import contextlib
import io
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

from app.config import Settings, main


def fake_env():
    return {
        "DATABASE_URL": "postgresql://fake_user:fake_password@db.invalid/fake_db",
        "GEMINI_API_KEY": "synthetic-gemini-token",
        "GEMINI_MODEL": "synthetic-model",
        "TWILIO_ACCOUNT_SID": "AC" + "0" * 32,
        "TWILIO_AUTH_TOKEN": "synthetic-twilio-token",
        "TWILIO_NUMBER": "+12025550101",
        "PUBLIC_BASE_URL": "https://example.invalid",
        "SESSION_SECRET": "synthetic-session-secret-" + "x" * 32,
    }


class ConfigTests(unittest.TestCase):
    def settings(self, overrides=None, missing=None):
        env = fake_env()
        if overrides:
            env.update(overrides)
        if missing:
            env.pop(missing)
        with patch.dict(os.environ, env, clear=True):
            return Settings(_env_file=None)

    def test_valid_settings(self):
        self.assertEqual(self.settings().gemini_model, "synthetic-model")

    def test_demo_default(self):
        self.assertTrue(self.settings().demo_mode)

    def test_demo_true(self):
        self.assertTrue(self.settings({"DEMO_MODE": "true"}).demo_mode)

    def test_non_demo_https(self):
        self.assertFalse(self.settings({"DEMO_MODE": "false"}).demo_mode)

    def test_non_demo_http_rejected(self):
        with self.assertRaises(ValidationError):
            self.settings({"DEMO_MODE": "false", "PUBLIC_BASE_URL": "http://example.invalid"})

    def test_demo_http_allowed(self):
        self.assertTrue(self.settings({"PUBLIC_BASE_URL": "http://localhost:8000"}).demo_mode)

    def test_invalid_demo_flag(self):
        with self.assertRaises(ValidationError):
            self.settings({"DEMO_MODE": "invalid"})

    def test_missing_database(self):
        with self.assertRaises(ValidationError):
            self.settings(missing="DATABASE_URL")

    def test_invalid_database(self):
        with self.assertRaises(ValidationError):
            self.settings({"DATABASE_URL": "https://example.invalid"})

    def test_missing_gemini_key(self):
        with self.assertRaises(ValidationError):
            self.settings(missing="GEMINI_API_KEY")

    def test_missing_model(self):
        with self.assertRaises(ValidationError):
            self.settings(missing="GEMINI_MODEL")

    def test_invalid_account_sid(self):
        with self.assertRaises(ValidationError):
            self.settings({"TWILIO_ACCOUNT_SID": "invalid"})

    def test_missing_twilio_token(self):
        with self.assertRaises(ValidationError):
            self.settings(missing="TWILIO_AUTH_TOKEN")

    def test_invalid_twilio_number(self):
        with self.assertRaises(ValidationError):
            self.settings({"TWILIO_NUMBER": "123"})

    def test_invalid_session_secret(self):
        with self.assertRaises(ValidationError):
            self.settings({"SESSION_SECRET": "short"})

    def test_optional_direct_database(self):
        self.assertIsNone(self.settings().direct_database_url)

    def test_valid_direct_database(self):
        self.assertIsNotNone(self.settings({"DIRECT_DATABASE_URL": fake_env()["DATABASE_URL"]}).direct_database_url)

    def test_optional_api_key_pair(self):
        self.assertIsNone(self.settings().twilio_api_key_sid)
        self.assertIsNone(self.settings().twilio_api_key_secret)

    def test_incomplete_api_key_pair(self):
        with self.assertRaises(ValidationError):
            self.settings({"TWILIO_API_KEY_SID": "SK" + "0" * 32})

    def test_complete_api_key_pair(self):
        self.assertIsNotNone(self.settings({"TWILIO_API_KEY_SID": "SK" + "0" * 32,
                                             "TWILIO_API_KEY_SECRET": "synthetic-key"}).twilio_api_key_secret)

    def test_example_keys(self):
        path = Path(__file__).resolve().parents[1] / ".env.example"
        values = dict(line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines()
                      if line.strip() and not line.lstrip().startswith("#") and "=" in line)
        self.assertEqual(set(values), {key.upper() for key in Settings.model_fields})
        self.assertEqual(values.pop("DEMO_MODE"), "true")
        self.assertTrue(all(not value.strip() for value in values.values()))

    def test_repr_redaction(self):
        output = repr(self.settings()) + str(self.settings())
        for key, value in fake_env().items():
            self.assertNotIn(value, output, key)

    def test_cli_success_redacted(self):
        settings = self.settings()
        out = io.StringIO()
        with patch("app.config.get_settings", return_value=settings), contextlib.redirect_stdout(out):
            self.assertEqual(main(), 0)
        self.assertIn("CONFIGURATION CHECK PASS", out.getvalue())
        for key, value in fake_env().items():
            self.assertNotIn(value, out.getvalue(), key)

    def test_cli_failure_redacted(self):
        out = io.StringIO()
        env = fake_env()
        env["DATABASE_URL"] = "invalid-sensitive-value"
        with patch.dict(os.environ, env, clear=True), patch("app.config.get_settings", side_effect=lambda: Settings(_env_file=None)), contextlib.redirect_stdout(out):
            self.assertEqual(main(), 1)
        self.assertIn("CONFIGURATION CHECK FAIL", out.getvalue())
        self.assertIn("DATABASE_URL", out.getvalue())
        self.assertNotIn("invalid-sensitive-value", out.getvalue())
        for key, value in fake_env().items():
            self.assertNotIn(value, out.getvalue(), key)


if __name__ == "__main__":
    unittest.main()
