import { useQuery } from "@tanstack/react-query";

import { api } from "../../api/client";
import { Alert, ErrorState, formatDate, LoadingRows, PageHeader } from "../../design/ui";

type TlsInfo = {
  mode: "off" | "selfsigned" | "provided";
  subject?: string;
  issuer?: string;
  not_after?: string;
  days_left?: number;
  san?: string[];
  self_signed?: boolean;
};

type EmailInfo = {
  enabled: boolean;
  host: string;
  port: number;
  use_tls: boolean;
  from_address: string;
  app_base_url: string;
  password_configured: boolean;
};

type SsoInfo = {
  enabled: boolean;
  authorization_endpoint: string;
  token_endpoint: string;
  userinfo_endpoint: string;
  jwks_endpoint: string;
  sign_algo: string;
  redirect_uri: string;
  secret_configured: boolean;
};

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5 sm:flex-row sm:gap-2">
      <span className="w-40 shrink-0 text-muted">{label}</span>
      <span className="break-all font-medium">{value}</span>
    </div>
  );
}

function TlsCard({ tls }: { tls: TlsInfo }) {
  const tone = tls.mode === "off" ? "warn" : tls.days_left !== undefined && tls.days_left < 30 ? "warn" : "ok";
  return (
    <div className="card card-pad flex flex-col gap-5">
      <div>
        <h2 className="text-xl">SSL / TLS certificate</h2>
        <p className="m-0 mt-2 text-muted">What nginx is currently serving HTTPS with.</p>
      </div>
      <Alert tone={tone}>
        {tls.mode === "off" && "TLS is switched off — traffic is plain HTTP. Fine for local testing, not for production."}
        {tls.mode === "selfsigned" && "Using a self-signed certificate, generated on first start. Browsers will warn visitors until you switch to one your IT team or a CA issued."}
        {tls.mode === "provided" && (tls.days_left !== undefined && tls.days_left < 30 ? `Certificate expires in ${tls.days_left} days. Replace it soon.` : "Using your own, provided certificate.")}
      </Alert>
      {tls.subject && (
        <div className="flex flex-col gap-2 text-[14px]">
          <Row label="Subject" value={tls.subject} />
          <Row label="Issuer" value={tls.issuer ?? ""} />
          <Row label="Valid until" value={tls.not_after ? formatDate(tls.not_after) : ""} />
          {!!tls.san?.length && <Row label="Alternative names" value={tls.san.join(", ")} />}
        </div>
      )}
      <div className="border-t border-line pt-4 text-[14px]">
        <h3 className="m-0 mb-2 text-[14px] font-semibold">How to switch to your own certificate</h3>
        <ol className="m-0 flex list-decimal flex-col gap-1.5 pl-5 text-muted">
          <li>Get <code>tls.crt</code> and <code>tls.key</code> from your IT team or CA, matching your domain name.</li>
          <li>Place both files in the host folder set as <code>TLS_CERT_DIR</code> in <code>.env</code> (default <code>./tls</code>).</li>
          <li>Set <code>TLS_MODE=provided</code> in <code>.env</code>.</li>
          <li>Restart: <code>docker compose up -d --build</code>. nginx picks up the new files, no data is touched.</li>
        </ol>
      </div>
    </div>
  );
}

function SsoCard({ sso }: { sso: SsoInfo }) {
  return (
    <div className="card card-pad flex flex-col gap-5">
      <div>
        <h2 className="text-xl">Single sign-on (SSO)</h2>
        <p className="m-0 mt-2 text-muted">Optional OIDC sign-in alongside username and password. Never creates accounts — a Super Admin still adds users first.</p>
      </div>
      <Alert tone={sso.enabled ? "ok" : "warn"}>{sso.enabled ? "SSO is on." : "SSO is off. Only username and password sign-in is available."}</Alert>
      {sso.enabled && (
        <div className="flex flex-col gap-2 text-[14px]">
          <Row label="Authorization endpoint" value={sso.authorization_endpoint} />
          <Row label="Token endpoint" value={sso.token_endpoint} />
          <Row label="Userinfo endpoint" value={sso.userinfo_endpoint} />
          <Row label="JWKS endpoint" value={sso.jwks_endpoint} />
          <Row label="Sign algorithm" value={sso.sign_algo} />
          <Row label="Client secret" value={sso.secret_configured ? "Configured" : "Missing"} />
        </div>
      )}
      <Row label="Redirect URI" value={sso.redirect_uri || "Set APP_BASE_URL to compute this"} />
      <div className="border-t border-line pt-4 text-[14px]">
        <h3 className="m-0 mb-2 text-[14px] font-semibold">How to connect Azure AD / Okta</h3>
        <ol className="m-0 flex list-decimal flex-col gap-1.5 pl-5 text-muted">
          <li>In your IdP, register a new app with redirect URI <code>{sso.redirect_uri || "<APP_BASE_URL>/api/v1/auth/oidc/callback"}</code>.</li>
          <li>Copy the client ID and secret, and the four OIDC endpoint URLs (or the discovery document).</li>
          <li>Set <code>OIDC_RP_CLIENT_ID</code> and the four <code>OIDC_OP_*_ENDPOINT</code> vars in <code>.env</code>.</li>
          <li>Put the client secret in a file and set <code>OIDC_RP_CLIENT_SECRET_FILE</code> to its path (never in <code>.env</code> directly).</li>
          <li>Restart: <code>docker compose up -d --build</code>. The sign-in page then shows an SSO button.</li>
          <li>SSO only signs in existing, active RedShadow users matched by email — add the user first under Users.</li>
        </ol>
      </div>
    </div>
  );
}

function EmailCard({ email }: { email: EmailInfo }) {
  return (
    <div className="card card-pad flex flex-col gap-5">
      <div>
        <h2 className="text-xl">Email (SMTP)</h2>
        <p className="m-0 mt-2 text-muted">Used for notifications and the remediation-assignment email. Users still opt in under their own notification settings.</p>
      </div>
      <Alert tone={email.enabled ? "ok" : "warn"}>{email.enabled ? "Email is on." : "Email is off. No notification or assignment emails are sent until EMAIL_HOST is set."}</Alert>
      {email.enabled && (
        <div className="flex flex-col gap-2 text-[14px]">
          <Row label="SMTP host" value={email.host} />
          <Row label="Port" value={String(email.port)} />
          <Row label="STARTTLS" value={email.use_tls ? "On" : "Off"} />
          <Row label="From address" value={email.from_address} />
          <Row label="App base URL" value={email.app_base_url || "Not set — links in emails will be relative"} />
          <Row label="SMTP password" value={email.password_configured ? "Configured" : "Missing"} />
        </div>
      )}
      <div className="border-t border-line pt-4 text-[14px]">
        <h3 className="m-0 mb-2 text-[14px] font-semibold">How to configure SMTP</h3>
        <ol className="m-0 flex list-decimal flex-col gap-1.5 pl-5 text-muted">
          <li>Get host, port, username and password from your mail provider (e.g. SMTP relay, SES, SendGrid).</li>
          <li>Set <code>EMAIL_HOST</code>, <code>EMAIL_PORT</code>, <code>EMAIL_HOST_USER</code>, <code>EMAIL_USE_TLS</code>, <code>EMAIL_FROM</code> and <code>APP_BASE_URL</code> in <code>.env</code>.</li>
          <li>Put the SMTP password in a file and set <code>EMAIL_HOST_PASSWORD_FILE</code> to its path (never in <code>.env</code> directly).</li>
          <li>Restart: <code>docker compose up -d --build</code>.</li>
        </ol>
      </div>
    </div>
  );
}

export function AdministrationPage() {
  const q = useQuery({ queryKey: ["system-tls-sso"], queryFn: () => api<{ tls: TlsInfo; sso: SsoInfo; email: EmailInfo }>("GET", "/system/tls-sso") });
  return (
    <>
      <PageHeader title="Administration" lead="Certificate, single sign-on and email configuration, with how-to instructions. Visible to Super Admins only." />
      {q.isPending && <LoadingRows rows={4} />}
      {q.isError && <ErrorState error={q.error} onRetry={() => void q.refetch()} />}
      {q.data && (
        <div className="grid gap-6 lg:grid-cols-2">
          <TlsCard tls={q.data.tls} />
          <SsoCard sso={q.data.sso} />
          <EmailCard email={q.data.email} />
        </div>
      )}
    </>
  );
}
