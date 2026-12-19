import os
import unittest
from unittest.mock import patch

from api.index import _sb_request


class _FakeResponse:
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return b"[]"


class SupabaseApiKeyHeaderTests(unittest.TestCase):
    def test_secret_key_is_never_sent_as_bearer_jwt(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["request"] = request
            return _FakeResponse()

        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
                "SUPABASE_SECRET_KEY": "sb_secret_test",
            },
            clear=True,
        ), patch("urllib.request.urlopen", side_effect=fake_urlopen):
            _sb_request("/rest/v1/admin_audit_log?select=id", "", service=True)

        request = captured["request"]
        self.assertEqual(request.get_header("Apikey"), "sb_secret_test")
        self.assertIsNone(request.get_header("Authorization"))

    def test_student_jwt_is_bearer_and_publishable_key_is_apikey(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["request"] = request
            return _FakeResponse()

        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
            },
            clear=True,
        ), patch("urllib.request.urlopen", side_effect=fake_urlopen):
            _sb_request("/rest/v1/learning_sessions?select=id", "student.jwt")

        request = captured["request"]
        self.assertEqual(request.get_header("Apikey"), "sb_publishable_test")
        self.assertEqual(request.get_header("Authorization"), "Bearer student.jwt")

    def test_existing_vercel_next_public_variables_configure_api(self):
        from api.index import _supabase_config

        with patch.dict(
            os.environ,
            {
                "NEXT_PUBLIC_SUPABASE_URL": "https://vercel-project.supabase.co/",
                "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY": "sb_publishable_vercel",
            },
            clear=True,
        ):
            self.assertEqual(
                _supabase_config(),
                ("https://vercel-project.supabase.co", "sb_publishable_vercel"),
            )

    def test_existing_next_supabase_variable_names_configure_api(self):
        from api.index import _supabase_config

        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://existing-project.supabase.co",
                "NEXT_SUPABASE_PUBLISHABLE_KEY": "sb_publishable_existing",
                "SUPABASE_SECRET_KEY": "sb_secret_backend_only",
            },
            clear=True,
        ):
            self.assertEqual(
                _supabase_config(),
                ("https://existing-project.supabase.co", "sb_publishable_existing"),
            )

    def test_server_only_variables_take_precedence_over_next_public_fallbacks(self):
        from api.index import _supabase_config

        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://server-project.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_server",
                "NEXT_PUBLIC_SUPABASE_URL": "https://fallback-project.supabase.co",
                "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY": "sb_publishable_fallback",
            },
            clear=True,
        ):
            self.assertEqual(
                _supabase_config(),
                ("https://server-project.supabase.co", "sb_publishable_server"),
            )


if __name__ == "__main__":
    unittest.main()
