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

    def test_authenticated_user_verifies_bearer_with_supabase_auth_user_endpoint(self):
        from api.index import _authenticated_user

        expected_user = {"id": "123e4567-e89b-12d3-a456-426614174000", "email": "student@example.test"}
        with patch("api.index._sb_request", return_value=(expected_user, None)) as request:
            user, token = _authenticated_user("Bearer signed.jwt.token")
        self.assertEqual(user, expected_user)
        self.assertEqual(token, "signed.jwt.token")
        request.assert_called_once_with("/auth/v1/user", "signed.jwt.token")

    def test_authenticated_user_rejects_missing_or_malformed_bearer(self):
        from fastapi import HTTPException
        from api.index import _authenticated_user

        for header in (None, "", "Basic token", "Bearer", "Bearer two tokens"):
            with self.subTest(header=header), self.assertRaises(HTTPException) as caught:
                _authenticated_user(header)
            self.assertEqual(caught.exception.status_code, 401)

    def test_authenticated_user_rejects_auth_response_without_user_id(self):
        from fastapi import HTTPException
        from api.index import _authenticated_user

        with patch("api.index._sb_request", return_value=({"email": "no-id@example.test"}, None)):
            with self.assertRaises(HTTPException) as caught:
                _authenticated_user("Bearer valid-shaped-token")
        self.assertEqual(caught.exception.status_code, 401)

    def test_supabase_forbidden_response_remains_403(self):
        import io
        from urllib.error import HTTPError
        from fastapi import HTTPException

        error = HTTPError(
            "https://example.supabase.co/rest/v1/student_profiles",
            403, "Forbidden", {}, io.BytesIO(b'{"message":"permission denied"}')
        )
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
        }, clear=True), patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(HTTPException) as caught:
                _sb_request("/rest/v1/student_profiles?select=user_id", "student.jwt")
        self.assertEqual(caught.exception.status_code, 403)

    def test_unauthorized_response_remains_401(self):
        import io
        from urllib.error import HTTPError
        from fastapi import HTTPException

        error = HTTPError(
            "https://example.supabase.co/auth/v1/user",
            401, "Unauthorized", {}, io.BytesIO(b'{"message":"invalid JWT"}')
        )
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
        }, clear=True), patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(HTTPException) as caught:
                _sb_request("/auth/v1/user", "bad.jwt")
        self.assertEqual(caught.exception.status_code, 401)

    def test_browser_safe_anon_key_is_supported_as_legacy_fallback(self):
        from api.index import _supabase_config

        with patch.dict(os.environ, {
            "NEXT_PUBLIC_SUPABASE_URL": "https://legacy-project.supabase.co",
            "NEXT_PUBLIC_SUPABASE_ANON_KEY": "legacy-anon-key",
        }, clear=True):
            self.assertEqual(
                _supabase_config(),
                ("https://legacy-project.supabase.co", "legacy-anon-key"),
            )


if __name__ == "__main__":
    unittest.main()
