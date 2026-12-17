import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.index import app


def test_local_guest_lesson_is_loopback_only_and_never_saved():
    mocked_result = {
        "ok": True,
        "lesson": {"steps": ["one", "two", "three"]},
        "saved": True,
        "session": {"id": "must-not-leak"},
    }
    with patch.dict(os.environ, {
        "ENVIRONMENT": "development",
        "MINDLOOM_LOCAL_GUEST_MODE": "1",
    }):
        with TestClient(app, client=("127.0.0.1", 12345)) as client:
            with patch("api.index._create_lesson", return_value=mocked_result) as create:
                response = client.post(
                    "/api/lesson",
                    json={"question": "Explain a concept"},
                )

    assert response.status_code == 200
    assert response.json()["saved"] is False
    assert "session" not in response.json()
    assert create.call_args.args[1:] == (None, None)


def test_guest_mode_is_disabled_outside_development():
    with patch.dict(os.environ, {
        "ENVIRONMENT": "production",
        "MINDLOOM_LOCAL_GUEST_MODE": "1",
    }):
        with TestClient(app, client=("127.0.0.1", 12345)) as client:
            response = client.post(
                "/api/lesson",
                json={"question": "Explain a concept"},
            )
    assert response.status_code == 401


def test_invalid_authorization_never_falls_back_to_guest():
    with patch.dict(os.environ, {
        "ENVIRONMENT": "development",
        "MINDLOOM_LOCAL_GUEST_MODE": "1",
    }):
        with TestClient(app, client=("127.0.0.1", 12345)) as client:
            with patch("api.index._create_lesson") as create:
                response = client.post(
                    "/api/lesson",
                    json={"question": "Explain a concept"},
                    headers={"Authorization": "Bearer invalid-token"},
                )
    assert response.status_code == 401
    create.assert_not_called()


def test_guest_mode_rejects_non_loopback_client():
    with patch.dict(os.environ, {
        "ENVIRONMENT": "development",
        "MINDLOOM_LOCAL_GUEST_MODE": "1",
    }):
        with TestClient(app, client=("192.0.2.10", 12345)) as client:
            response = client.post(
                "/api/lesson",
                json={"question": "Explain a concept"},
            )
    assert response.status_code == 401
