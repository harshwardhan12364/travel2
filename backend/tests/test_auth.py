import asyncio

import httpx
import pytest
from fastapi import HTTPException

from app.core import auth
from app.core.config import settings


def test_get_current_user_verifies_token_with_supabase(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "https://project.example")
    monkeypatch.setattr(settings, "supabase_anon_key", "test-anon")

    class FakeAsyncClient:
        def __init__(self, timeout):
            self.timeout = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def get(self, url, headers):
            assert url == "https://project.example/auth/v1/user"
            assert headers == {
                "apikey": "test-anon",
                "Authorization": "Bearer test-token",
            }
            return httpx.Response(200, json={"id": "user-123", "email": "user@example.test"})

    monkeypatch.setattr(auth.httpx, "AsyncClient", FakeAsyncClient)

    user = asyncio.run(auth.get_current_user("Bearer test-token"))

    assert user == {
        "id": "user-123",
        "email": "user@example.test",
        "role": "authenticated",
    }


def test_get_current_user_rejects_invalid_supabase_session(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "https://project.example")
    monkeypatch.setattr(settings, "supabase_anon_key", "test-anon")

    class FakeAsyncClient:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

        async def get(self, url, headers):
            return httpx.Response(401, json={"message": "invalid token"})

    monkeypatch.setattr(auth.httpx, "AsyncClient", FakeAsyncClient)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(auth.get_current_user("Bearer invalid"))

    assert exc_info.value.status_code == 401


def test_get_current_user_requires_bearer_token():
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(auth.get_current_user(None))

    assert exc_info.value.status_code == 401
