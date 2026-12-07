"""Create notifications. Call inside the transaction of the change being announced."""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, send_mail
from django.db import models, transaction
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Notification, NotificationPreference

# Notification kinds grouped for muting. Anything not listed falls under "other" and cannot be muted.
GROUPS = {"engagement": "Engagement changes", "assignments": "Assignments", "findings": "Finding updates",
          "deadlines": "Due dates and overdue", "retests": "Retests"}  # fmt: skip
EMAIL_GROUPS = {"assignments", "deadlines", "retests"}
_BY_KIND = {"finding.assigned": "assignments", "finding.due_soon": "deadlines", "finding.overdue": "deadlines",
            "scenario.due_soon": "deadlines", "scenario.overdue": "deadlines",
            "scenario.deferred_due": "deadlines"}


def group_of(kind: str) -> str:
    if kind in _BY_KIND:
        return _BY_KIND[kind]
    head = kind.split(".")[0]
    return {"engagement": "engagement", "finding": "findings", "retest": "retests"}.get(head, "other")


def _email(rows, group: str) -> None:
    """Send after the surrounding transaction commits. Failures are swallowed: email is a courtesy."""
    if not settings.EMAIL_ENABLED or group not in EMAIL_GROUPS:
        return
    wanted = set(
        NotificationPreference.objects.filter(
            user_id__in=[r.recipient_id for r in rows], email_enabled=True
        ).values_list("user_id", flat=True)
    )
    for r in rows:
        if r.recipient_id in wanted and r.recipient.email:
            link = f"{settings.APP_BASE_URL}{r.link}" if settings.APP_BASE_URL and r.link else ""
            transaction.on_commit(
                lambda r=r, link=link: send_mail(
                    f"RedShadow: {r.title}",
                    "\n".join(x for x in (r.title, r.body, link) if x),
                    None,
                    [r.recipient.email],
                    fail_silently=True,
                )
            )


def notify(
    users, kind: str, title: str, *, body: str = "", link: str = "", actor=None, engagement=None, dedupe_key: str = ""
) -> int:
    """One notification per distinct active user. The actor never notifies themself. With ``dedupe_key`` a user
    who already has a notification of this kind and key is skipped. Returns the count."""
    seen: dict = {}
    for user in users:
        if user is None or not user.is_active or (actor is not None and user.pk == actor.pk):
            continue
        seen[user.pk] = user
    group = group_of(kind)
    if seen and group != "other":
        muted = NotificationPreference.objects.filter(user_id__in=seen, muted__contains=[group])
        for uid in muted.values_list("user_id", flat=True):
            seen.pop(uid, None)
    if dedupe_key and seen:
        have = Notification.objects.filter(kind=kind, dedupe_key=dedupe_key, recipient_id__in=seen)
        for rid in have.values_list("recipient_id", flat=True):
            seen.pop(rid, None)
    rows = [
        Notification(
            recipient=user,
            actor=actor,
            kind=kind,
            title=title[:200],
            body=body[:400],
            link=link[:200],
            engagement_id=engagement.pk if engagement is not None else None,
            dedupe_key=dedupe_key,
        )
        for user in seen.values()
    ]
    Notification.objects.bulk_create(rows)
    _email(rows, group)
    return len(rows)


def send_remediation_assignment_email(user, actor, eng) -> None:
    """Branded assignment email for a Remediation member, with the finding counts they'll own on this
    engagement. Sent in addition to the in-app notification; never raises (email is a courtesy)."""
    from apps.findings.selectors import scope_findings

    if not settings.EMAIL_ENABLED or not user.email:
        return
    if not NotificationPreference.objects.filter(user=user, email_enabled=True).exists():
        return
    counts = dict(
        scope_findings(user).filter(engagement=eng).values_list("severity").annotate(n=models.Count("id"))
    )
    context = {
        "actor_name": actor.display_name or actor.email,
        "actor_role": actor.role.name if actor.role_id else "",
        "engagement_ref": eng.ref,
        "engagement_name": eng.name,
        "total": sum(counts.values()),
        "critical": counts.get("critical", 0),
        "high": counts.get("high", 0),
        "medium": counts.get("medium", 0),
        "low": counts.get("low", 0) + counts.get("info", 0),
        "days_left": max((eng.end_date - timezone.localdate()).days, 0),
        "due_date": eng.end_date.strftime("%d %B %Y"),
        "link": f"{settings.APP_BASE_URL}{eng_link(eng)}" if settings.APP_BASE_URL else eng_link(eng),
    }
    text_body = render_to_string("notifications/email/engagement_assigned.txt", context)
    html_body = render_to_string("notifications/email/engagement_assigned.html", context)
    subject = f"RedShadow: you've been assigned to {eng.ref}"

    def _send():
        msg = EmailMultiAlternatives(subject, text_body, None, [user.email])
        msg.attach_alternative(html_body, "text/html")
        msg.send(fail_silently=True)

    transaction.on_commit(_send)


def engagement_people(eng):
    """Team members and the lead."""
    from apps.engagements.models import EngagementMembership

    people = [m.user for m in EngagementMembership.objects.filter(engagement=eng).select_related("user")]
    return people + ([eng.lead] if eng.lead_id else [])


def finding_people(f):
    return [f.reported_by, f.assigned_pentester, f.remediation_owner]


def eng_link(eng) -> str:
    return f"/engagements/{eng.pk}"


def finding_link(f) -> str:
    return f"/findings/{f.pk}"


def mark_read(user, ids=None) -> int:
    qs = Notification.objects.filter(recipient=user, read_at__isnull=True)
    if ids is not None:
        qs = qs.filter(pk__in=ids)
    return qs.update(read_at=timezone.now())
