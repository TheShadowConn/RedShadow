"""Administration page: TLS/SSO status, and that only a Super Admin can see it."""

from tests.conftest import signed_in
from tests.test_findings import API
from tests.world import build_world


class TestTlsSso:
    def test_super_admin_sees_status(self, admin_client):
        r = admin_client.get(f"{API}/system/tls-sso")
        assert r.status_code == 200, r.content
        data = r.json()
        assert data["tls"]["mode"] in ("off", "selfsigned", "provided")
        assert "enabled" in data["sso"]
        assert "enabled" in data["email"]

    def test_others_are_refused(self, admin, admin_client):
        w = build_world(admin)
        for user in (w.p1, w.r1):
            assert signed_in(user).get(f"{API}/system/tls-sso").status_code == 403

    def test_sso_client_secret_is_never_returned(self, admin_client, settings):
        settings.OIDC_ENABLED = True
        settings.OIDC_RP_CLIENT_SECRET = "super-secret-value"
        r = admin_client.get(f"{API}/system/tls-sso")
        assert "super-secret-value" not in r.content.decode()
        assert r.json()["sso"]["secret_configured"] is True
