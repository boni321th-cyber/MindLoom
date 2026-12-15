import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from api.index import AttemptCreate, _db_request, _record_assessment, _verified_student


class ProgressSecurityBoundaryTests(unittest.TestCase):
    def test_missing_or_malformed_bearer_is_rejected_before_network_call(self):
        with patch("api.index.httpx.get") as request:
            for value in (None, "", "Basic abc", "Bearer "):
                with self.subTest(value=value):
                    with self.assertRaises(HTTPException) as caught:
                        _verified_student(value)
                    self.assertEqual(caught.exception.status_code, 401)
            request.assert_not_called()

    def test_oversized_access_token_is_rejected(self):
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "test-publishable-key",
            "SUPABASE_SECRET_KEY": "test-secret-key",
        }), patch("api.index.httpx.get") as request:
            with self.assertRaises(HTTPException) as caught:
                _verified_student("Bearer " + ("x" * 8193))
            self.assertEqual(caught.exception.status_code, 401)
            request.assert_not_called()

    def test_supabase_identity_endpoint_must_confirm_token(self):
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "test-publishable-key",
            "SUPABASE_SECRET_KEY": "test-secret-key",
        }), patch("api.index.httpx.get", return_value=SimpleNamespace(status_code=401)) as request:
            with self.assertRaises(HTTPException) as caught:
                _verified_student("Bearer expired-token")
            self.assertEqual(caught.exception.status_code, 401)
            self.assertEqual(request.call_args.kwargs["headers"]["Authorization"], "Bearer expired-token")
            self.assertEqual(request.call_args.kwargs["headers"]["apikey"], "test-publishable-key")

    def test_identity_response_must_contain_a_user_id(self):
        fake = SimpleNamespace(status_code=200, json=lambda: {"email": "student@example.test"})
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "test-publishable-key",
            "SUPABASE_SECRET_KEY": "test-secret-key",
        }), patch("api.index.httpx.get", return_value=fake):
            with self.assertRaises(HTTPException) as caught:
                _verified_student("Bearer accepted-token")
            self.assertEqual(caught.exception.status_code, 401)

    def test_attempt_cannot_be_attached_to_another_students_session(self):
        payload = AttemptCreate(
            session_id="foreign-session",
            subject="mathematics",
            topic_key="linear-equations",
            skill_key="linear-equations",
            is_correct=False,
            error_code="other",
        )
        with patch("api.index._db_request", return_value=[]) as db:
            with self.assertRaises(HTTPException) as caught:
                _record_assessment(payload, "verified-student-a")
        self.assertEqual(caught.exception.status_code, 404)
        self.assertEqual(db.call_count, 1)
        self.assertEqual(db.call_args.kwargs["params"]["student_id"], "eq.verified-student-a")

    def test_attempt_subject_and_topic_must_match_owned_session(self):
        payload = AttemptCreate(
            session_id="owned-session",
            subject="physics",
            topic_key="wrong-topic",
            skill_key="newtons-second-law",
            is_correct=True,
        )
        owned_session = [{"id": "owned-session", "subject": "physics", "topic_key": "motion"}]
        with patch("api.index._db_request", return_value=owned_session) as db:
            with self.assertRaises(HTTPException) as caught:
                _record_assessment(payload, "verified-student-a")
        self.assertEqual(caught.exception.status_code, 409)
        self.assertEqual(db.call_count, 1)

    def test_database_secret_is_sent_only_as_apikey_not_bearer(self):
        fake = SimpleNamespace(status_code=200, content=b"[]", json=lambda: [])
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "test-publishable-key",
            "SUPABASE_SECRET_KEY": "test-server-secret",
        }), patch("api.index.httpx.request", return_value=fake) as request:
            self.assertEqual(_db_request("GET", "learning_sessions", params={"limit": "1"}), [])
            headers = request.call_args.kwargs["headers"]
            self.assertEqual(headers["apikey"], "test-server-secret")
            self.assertNotIn("Authorization", headers)
            self.assertNotIn("test-server-secret", str(request.call_args.kwargs.get("json")))


if __name__ == "__main__":
    unittest.main()
