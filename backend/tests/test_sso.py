import pytest
from django.test import Client as DjangoClient

from apps.accounts.oidc import RedShadowOIDCBackend
from tests.world import build_world


@pytest.fixture
def w(admin):
    return build_world(admin)


def _configure(settings):
    settings.OIDC_RP_CLIENT_ID = "test-client"
    settings.OIDC_RP_CLIENT_SECRET = "test-secret"
    settings.OIDC_OP_AUTHORIZATION_ENDPOINT = "https://idp.example/authorize"
    settings.OIDC_OP_TOKEN_ENDPOINT = "https://idp.example/token"
    settings.OIDC_OP_USER_ENDPOINT = "https://idp.example/userinfo"
    settings.OIDC_OP_JWKS_ENDPOINT = "https://idp.example/jwks"
    settings.APP_BASE_URL = "https://redshadow.example"


def _stub_token_exchange(monkeypatch, email):
    monkeypatch.setattr(
        RedShadowOIDCBackend, "get_token", lambda self, payload: {"id_token": "x", "access_token": "y"}
    )
    monkeypatch.setattr(RedShadowOIDCBackend, "verify_token", lambda self, token, **kw: {"nonce": kw.get("nonce")})
    monkeypatch.setattr(RedShadowOIDCBackend, "get_userinfo", lambda self, *a: {"email": email})


def _state_from_redirect(location: str) -> str:
    return location.split("state=")[1].split("&")[0]


@pytest.mark.django_db
class TestCsrfReportsSsoAvailability:
    def test_disabled_by_default(self, client):
        assert client.get("/api/v1/auth/csrf").json()["ssoEnabled"] is False

    def test_enabled_once_configured(self, settings, client):
        _configure(settings)
        body = client.get("/api/v1/auth/csrf").json()
        assert body["ssoEnabled"] is True
        assert body["ssoLoginUrl"] == "/api/v1/auth/oidc/login"


@pytest.mark.django_db
class TestSsoLogin:
    def test_request_view_redirects_to_idp(self, settings, w):
        _configure(settings)
        resp = DjangoClient().get("/api/v1/auth/oidc/login")
        assert resp.status_code == 302
        assert resp["Location"].startswith("https://idp.example/authorize?")

    def test_callback_logs_in_an_existing_active_user_by_email_case_insensitively(self, settings, w, monkeypatch):
        _configure(settings)
        _stub_token_exchange(monkeypatch, w.p1.email.upper())
        client = DjangoClient()
        init = client.get("/api/v1/auth/oidc/login")
        state = _state_from_redirect(init["Location"])

        resp = client.get(f"/api/v1/auth/oidc/callback?code=abc&state={state}")
        assert resp.status_code == 302
        assert resp["Location"] == "https://redshadow.example/"
        assert client.session.get("uid") == str(w.p1.pk)

    def test_callback_rejects_unknown_email_and_starts_no_session(self, settings, w, monkeypatch):
        _configure(settings)
        _stub_token_exchange(monkeypatch, "nobody@example.com")
        client = DjangoClient()
        init = client.get("/api/v1/auth/oidc/login")
        state = _state_from_redirect(init["Location"])

        resp = client.get(f"/api/v1/auth/oidc/callback?code=abc&state={state}")
        assert resp.status_code == 302
        assert resp["Location"] == "https://redshadow.example/login?sso_error=no_account"
        assert "uid" not in client.session

    def test_callback_rejects_a_deactivated_user(self, settings, w, monkeypatch):
        _configure(settings)
        w.p1.is_active = False
        w.p1.save()
        _stub_token_exchange(monkeypatch, w.p1.email)
        client = DjangoClient()
        init = client.get("/api/v1/auth/oidc/login")
        state = _state_from_redirect(init["Location"])

        resp = client.get(f"/api/v1/auth/oidc/callback?code=abc&state={state}")
        assert resp["Location"] == "https://redshadow.example/login?sso_error=no_account"
        assert "uid" not in client.session
