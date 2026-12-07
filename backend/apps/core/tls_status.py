"""Read-only facts about the active TLS certificate, for the Administration page.

Mirrors nginx/40-select-tls-mode.sh's path choice: selfsigned reads the secrets-init
generated cert, provided reads the operator's own file, off has none to read.
"""

import datetime
from pathlib import Path

from cryptography import x509
from django.conf import settings

SELFSIGNED_CERT = Path("/data/tls-selfsigned/tls.crt")
PROVIDED_CERT = Path("/data/tls-provided/tls.crt")


def _cn(name: x509.Name) -> str:
    attrs = name.get_attributes_for_oid(x509.oid.NameOID.COMMON_NAME)
    return attrs[0].value if attrs else str(name)


def tls_overview() -> dict:
    mode = settings.TLS_MODE
    out = {"mode": mode}
    if mode == "off":
        return out
    path = SELFSIGNED_CERT if mode == "selfsigned" else PROVIDED_CERT
    try:
        cert = x509.load_pem_x509_certificate(path.read_bytes())
    except (FileNotFoundError, ValueError):
        return out
    try:
        ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
        san = ext.value.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        san = []
    not_after = cert.not_valid_after_utc
    out.update(
        {
            "subject": _cn(cert.subject),
            "issuer": _cn(cert.issuer),
            "not_after": not_after.isoformat(),
            "days_left": (not_after - datetime.datetime.now(datetime.UTC)).days,
            "san": san,
            "self_signed": cert.issuer == cert.subject,
        }
    )
    return out
