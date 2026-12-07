"""Single sign-on (OIDC), layered on RedShadow's own cookie session (``services.start_session``)
rather than django.contrib.auth's session keys: mozilla-django-oidc handles the authorization-code
exchange and ID-token verification, this module only decides who a verified identity maps to."""

from django.conf import settings
from django.http import HttpResponseRedirect
from mozilla_django_oidc.auth import OIDCAuthenticationBackend
from mozilla_django_oidc.views import OIDCAuthenticationCallbackView

from apps.audit import service as audit

from . import services
from .models import User


class RedShadowOIDCBackend(OIDCAuthenticationBackend):
    """Matches a verified OIDC identity to an existing, active RedShadow user by email. Never
    creates an account: accounts are provisioned by a Super Admin, same as password sign-in."""

    def filter_users_by_claims(self, claims):
        email = services.normalize_email(claims.get("email", ""))
        if not email:
            return User.objects.none()
        return User.objects.filter(email=email, is_active=True)

    def verify_claims(self, claims):
        return bool(claims.get("email"))

    def update_user(self, user, claims):
        return user  # role and display name are admin-managed, never overwritten by the IdP


class RedShadowOIDCCallbackView(OIDCAuthenticationCallbackView):
    """Starts RedShadow's own session instead of django.contrib.auth's, on a successful match."""

    def login_success(self):
        services.start_session(self.request, self.user, mfa_verified=False)
        audit.record("auth.login", request=self.request, actor=self.user, metadata={"method": "sso"})
        return HttpResponseRedirect(self.success_url)

    @property
    def success_url(self):
        return f"{settings.APP_BASE_URL}/"

    @property
    def failure_url(self):
        return f"{settings.APP_BASE_URL}/login?sso_error=no_account"
