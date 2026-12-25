"""Settings parsing and CORS origin handling."""


def test_cors_origin_list_parsing(settings):
    origins = settings.cors_origin_list
    assert "http://localhost:5173" in origins
    assert all(o == o.strip() and o for o in origins)


def test_jwks_url_derived(settings):
    # SUPABASE_URL is empty in tests -> no jwks url.
    assert settings.effective_jwks_url is None


def test_defaults_are_safe(settings):
    assert settings.max_request_bytes >= 5 * 1024 * 1024
    assert settings.max_audio_seconds == 60
    assert settings.ai_daily_call_budget > 0
