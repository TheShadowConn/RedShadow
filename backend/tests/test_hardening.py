"""Regressions from the 1.5.3 security audit."""

import pytest

from apps.reports.render import _css_string

from .conftest import PASSWORD, Api

LOGIN = "/api/v1/auth/login"
VERIFY = "/api/v1/auth/mfa/verify"


@pytest.mark.django_db
def test_signing_in_again_does_not_reset_code_guesses(admin):
    for _ in range(5):
        c = Api()
        r = c.post(LOGIN, {"email": admin.email, "password": PASSWORD}, format="json")
        assert r.status_code == 200, r.content
        c.post(VERIFY, {"code": "000000"}, format="json")
    admin.refresh_from_db()
    assert admin.is_locked


@pytest.mark.django_db
def test_wrong_current_password_counts_toward_lockout(pentester):
    c = Api()
    c.login(pentester)
    body = {"current_password": "wrong", "new_password": "Another-Long-Passphrase-1"}
    for _ in range(5):
        c.post("/api/v1/auth/password/change", body, format="json")
    pentester.refresh_from_db()
    assert pentester.is_locked


def test_report_footer_cannot_close_the_style_element():
    assert "</style" not in _css_string("</style><h1>x</h1>")
