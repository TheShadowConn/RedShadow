"""Engagement checklist: super-admin-only to-do list with due dates, surfaced on the admin dashboard."""

import pytest

from apps.audit.models import AuditEvent
from apps.rbac.catalogue import PERMISSIONS
from tests.conftest import make_role, make_user, signed_in
from tests.test_findings import API
from tests.world import build_world


@pytest.fixture
def w(admin):
    return build_world(admin)


def curl(eng, item=None):
    return f"{API}/engagements/{eng.pk}/checklist" + (f"/{item}" if item else "")


def test_permissions_are_platform_and_admin_only_by_default(admin):
    assert PERMISSIONS["engagement_checklist.view"][0] == "platform"
    assert PERMISSIONS["engagement_checklist.manage"][0] == "platform"
    for role in ("pentester", "remediation", "external_vendor"):
        from apps.rbac.models import Role

        codes = set(Role.objects.get(system_key=role).permissions.values_list("code", flat=True))
        assert not codes & {"engagement_checklist.view", "engagement_checklist.manage"}


def test_add_update_delete_and_audit(w, admin_client):
    r = admin_client.post(curl(w.eng_a), {"title": "Schedule kickoff", "due_date": "2026-12-10"}, format="json")
    assert r.status_code == 201
    item = r.json()
    assert item["title"] == "Schedule kickoff" and item["due_date"] == "2026-12-10" and item["done"] is False

    r = admin_client.patch(curl(w.eng_a, item["id"]), {"done": True}, format="json")
    assert r.status_code == 200 and r.json()["done"] is True

    assert admin_client.get(curl(w.eng_a)).json()[0]["done"] is True
    assert admin_client.delete(curl(w.eng_a, item["id"])).status_code == 204
    assert admin_client.get(curl(w.eng_a)).json() == []

    actions = set(AuditEvent.objects.filter(action__startswith="engagement.checklist_item_").values_list("action", flat=True))
    assert actions == {"engagement.checklist_item_added", "engagement.checklist_item_updated", "engagement.checklist_item_deleted"}


def test_validation(w, admin_client):
    for bad in ({"title": ""}, {"title": "x", "due_date": "not-a-date"}, {"title": "x", "extra": 1}):
        assert admin_client.post(curl(w.eng_a), bad, format="json").status_code == 400, bad


def test_item_of_another_engagement_is_404(w, admin_client):
    iid = admin_client.post(curl(w.eng_a), {"title": "x"}, format="json").json()["id"]
    assert admin_client.patch(curl(w.eng_b, iid), {"done": True}, format="json").status_code == 404
    assert admin_client.delete(curl(w.eng_b, iid)).status_code == 404


def test_archived_engagement_is_read_only(w, admin_client):
    w.eng_a.status = "completed"
    w.eng_a.save()
    assert admin_client.post(f"{API}/engagements/{w.eng_a.pk}/archive", {"version": 1}, format="json").status_code == 200
    assert admin_client.post(curl(w.eng_a), {"title": "x"}, format="json").status_code == 409


@pytest.mark.parametrize("who", ["p1", "r1"])
def test_staff_without_permission_denied(w, who):
    client = signed_in(getattr(w, who))
    assert client.get(curl(w.eng_a)).status_code == 403
    assert client.post(curl(w.eng_a), {"title": "x"}, format="json").status_code == 403


def test_custom_role_view_only(w, admin_client):
    role = make_role("Scheduler", ["engagement_checklist.view", "engagements.view"], all_engagements=True)
    user = make_user("sched@example.com", role)
    admin_client.post(curl(w.eng_a), {"title": "x"}, format="json")
    client = signed_in(user)
    assert client.get(curl(w.eng_a)).status_code == 200
    assert client.post(curl(w.eng_a), {"title": "y"}, format="json").status_code == 403


def test_admin_dashboard_shows_due_items_and_hidden_without_permission(w, admin_client):
    admin_client.post(curl(w.eng_a), {"title": "Overdue", "due_date": "2000-01-01"}, format="json")
    admin_client.post(curl(w.eng_b), {"title": "No date"}, format="json")
    dash = admin_client.get(f"{API}/dashboards/admin").json()
    assert dash["checklist"] is not None
    titles = [i["title"] for i in dash["checklist"]["items"]]
    assert "Overdue" in titles

    client = signed_in(w.p1)
    dash = client.get(f"{API}/dashboards/pentester").json()
    assert "checklist" not in dash
