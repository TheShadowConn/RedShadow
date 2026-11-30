"""Regressions from the 1.5.3 security audit."""

import pytest

from apps.engagements.models import EngagementMembership
from apps.rbac.guards import wider_finding_scope
from apps.reports.render import _css_string

from .conftest import PASSWORD, Api, make_role, make_user, signed_in
from .world import build_world

LOGIN = "/api/v1/auth/login"
VERIFY = "/api/v1/auth/mfa/verify"


@pytest.fixture
def w(admin):
    return build_world(admin)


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


def test_finding_scope_order():
    assert wider_finding_scope("all", "own") and wider_finding_scope("own", "assigned")
    assert not wider_finding_scope("assigned", "own") and not wider_finding_scope("all", "all")


@pytest.mark.django_db
def test_narrow_role_manager_cannot_create_a_role_that_sees_everything():
    manager = make_role("Narrow manager", ["roles.view", "roles.manage"], finding_scope="assigned")
    c = signed_in(make_user("narrow@example.com", manager))
    for body in ({"name": "Default scope"}, {"name": "Wide", "finding_scope": "all"}):
        assert c.post("/api/v1/roles", body, format="json").status_code == 403
    assert c.post("/api/v1/roles", {"name": "Same", "finding_scope": "assigned"}, format="json").status_code == 201


@pytest.mark.django_db
def test_narrow_member_manager_cannot_widen_finding_scope(w):
    lead = make_role("Team lead", ["engagements.view", "engagements.manage_members"])
    delegate, other = make_user("lead@example.com", lead), make_user("other@example.com", make_role("Viewer"))
    EngagementMembership.objects.create(engagement=w.eng_a, user=delegate, finding_scope="assigned")
    c, url = signed_in(delegate), f"/api/v1/engagements/{w.eng_a.pk}/members"
    add = {"user": str(other.pk)}
    assert c.post(url, {**add, "finding_scope": "all"}, format="json").status_code == 403
    assert c.post(url, add, format="json").status_code == 403  # the role's own scope is "all"
    assert c.post(url, {**add, "finding_scope": "assigned"}, format="json").status_code == 201
    for value in ("all", "own", ""):
        assert c.patch(f"{url}/{other.pk}", {"finding_scope": value}, format="json").status_code == 403, value
