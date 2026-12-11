from supabase import create_client

from app.core.config import settings


def get_supabase_client(access_token: str | None = None):
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise RuntimeError("Supabase is not configured")
    client = create_client(settings.supabase_url, settings.supabase_anon_key)
    if access_token:
        client.postgrest.auth(access_token)
    return client
