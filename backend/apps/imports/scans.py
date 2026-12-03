"""Turn scanner output (Nessus, Burp, Nmap, OWASP ZAP, Nuclei) into the same table a CSV upload gives, so that
mapping, checking, preview, duplicate detection and the import itself are shared with CSV.

The XML is untrusted: it is read with defusedxml, which refuses entity expansion and external references. JSON
carries no such risk (no entities, no external references) and is read with the standard library.
"""

import base64
import binascii
import io
import ipaddress
import json
import re
from dataclasses import dataclass
from html import unescape
from urllib.parse import urlsplit

from defusedxml import DefusedXmlException
from defusedxml.ElementTree import ParseError as XmlError
from defusedxml.ElementTree import iterparse

from apps.findings import cvss

from .parsing import MAX_ROWS, Parsed, ParseError

MAX_BYTES = 50 * 1024 * 1024
EXTENSIONS = {"nessus", "xml", "json"}
TEXT_LIMIT = 40_000
TAG_RE = re.compile(r"<[^>]+>")
CWE_RE = re.compile(r"CWE-(\d{1,6})")

FINDING_HEADERS = [
    "Title", "Severity", "CVSS vector", "Description", "Recommendation", "Technical details", "Proof of concept",
    "Endpoint", "Asset", "CWE", "References",
]  # fmt: skip
ASSET_HEADERS = ["Name", "Asset type", "IP address", "Hostname", "URL", "Open ports"]

NESSUS_SEVERITY = {"0": "info", "1": "low", "2": "medium", "3": "high", "4": "critical"}
BURP_SEVERITY = {"information": "info", "info": "info", "low": "low", "medium": "medium", "high": "high"}
ZAP_SEVERITY = {"0": "info", "1": "low", "2": "medium", "3": "high"}
NUCLEI_SEVERITIES = {"info", "low", "medium", "high", "critical"}


@dataclass
class Host:
    ip: str = ""
    name: str = ""
    url: str = ""
    ports: str = ""


def is_scan(data: bytes) -> bool:
    head = data[:512].lstrip(b"\xef\xbb\xbf \t\r\n")
    return head[:1] in (b"<", b"{", b"[")


def parse(data: bytes, kind: str, *, include_info: bool = False, known_cwes: set[int] | None = None) -> Parsed:
    """``kind`` is "findings" or "assets". For assets, only the hosts of the scan are read."""
    if len(data) > MAX_BYTES:
        raise ParseError(f"The file is larger than {MAX_BYTES // (1024 * 1024)} MB.")
    try:
        head = data.lstrip(b"\xef\xbb\xbf \t\r\n")[:1]
        if head == b"<":
            root = _root_tag(data)
            if root == "NessusClientData_v2":
                findings, reader = _nessus, "nessus"
            elif root == "issues":
                findings, reader = _burp, "burp"
            elif root == "nmaprun":
                findings, reader = _nmap, "nmap"
            elif root == "OWASPZAPReport":
                findings, reader = _zap_xml, "zap"
            else:
                raise ParseError(
                    "This is not a Nessus (.nessus), Burp (XML issues), Nmap (-oX) or ZAP (XML) file."
                )
        elif head in (b"{", b"["):
            findings, reader = _json, _sniff_json_reader(data)
        else:
            raise ParseError("This is not a Nessus, Burp, Nmap, ZAP or Nuclei scan file.")
        if reader == "nmap" and kind != "assets":
            raise ParseError("Nmap results list hosts and ports, not vulnerabilities. Import this file as assets.")
        if reader in ("zap", "nuclei") and kind == "assets":
            raise ParseError("This file lists vulnerabilities, not hosts. Import it as findings.")

        hosts: dict[tuple, Host] = {}
        rows: list[list[str]] = []
        for host, issue in findings(data):
            if host.ip or host.name or host.url:
                kept = hosts.setdefault((host.ip, host.name, host.url), host)
                kept.ports = kept.ports or host.ports
            if kind == "assets" or issue is None:
                continue
            if issue["severity"] == "info" and not include_info:
                continue
            rows.append(_finding_row(issue, known_cwes or set()))
            if len(rows) > MAX_ROWS:
                raise ParseError(f"The scan has more than {MAX_ROWS:,} results. Split it and import the parts.")
    except DefusedXmlException:
        raise ParseError("The file uses XML features that are not allowed (entities or external references).") from None
    except XmlError:
        raise ParseError("The file is not well-formed XML. Export it again from the scanner.") from None

    if kind == "assets":
        rows = [_asset_row(h) for h in hosts.values()]
        headers = ASSET_HEADERS
        if len(rows) > MAX_ROWS:
            raise ParseError(f"The scan has more than {MAX_ROWS:,} hosts. Split it and import the parts.")
        if not rows:
            raise ParseError("The scan names no hosts.")
    else:
        headers = FINDING_HEADERS
        if not rows:
            raise ParseError("The scan has no results to import. Informational results are left out unless you ask.")
    return Parsed(encoding="xml", delimiter="", headers=list(headers), rows=iter(enumerate(rows, 1)), reader=reader)


def _root_tag(data: bytes) -> str:
    for _, element in iterparse(io.BytesIO(data), events=("start",)):
        return element.tag
    raise ParseError("The file is empty.")


def _elements(data: bytes, tag: str):
    """Each finished element with that tag, freed after use so a large scan does not fill memory."""
    for _, element in iterparse(io.BytesIO(data), events=("end",)):
        if element.tag == tag:
            yield element
            element.clear()


def _is_ip(text: str) -> bool:
    try:
        ipaddress.ip_address(text)
    except ValueError:
        return False
    return True


def _text(element, name: str) -> str:
    return (element.findtext(name) or "").strip()


def _plain(html: str) -> str:
    """Burp writes HTML fragments. Keep the words and the line breaks."""
    text = re.sub(r"<\s*(br|/p|/li|/h\d|/div)\s*/?>", "\n", html, flags=re.I)
    text = unescape(TAG_RE.sub("", text))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _fenced(text: str) -> str:
    """Scanner output shown as it is, not read as Markdown."""
    text = text.replace("\x00", "").strip()  # a captured request body can hold bytes the database refuses
    if not text:
        return ""
    return "~~~~\n" + text[:TEXT_LIMIT].replace("~~~~", "~ ~ ~ ~") + "\n~~~~"


def _links(text: str) -> list[str]:
    found = []
    for part in re.findall(r"https?://[^\s\"'<>]+", text):
        url = part.rstrip(".,)")[:500]
        if urlsplit(url).netloc and url not in found:
            found.append(url)
    return found[:20]


def _nessus(data: bytes):
    for report_host in _elements(data, "ReportHost"):
        props = {t.get("name"): (t.text or "").strip() for t in report_host.iterfind("HostProperties/tag")}
        name = (report_host.get("name") or "").strip()
        ip = props.get("host-ip", "")
        if _is_ip(name):  # an address is never a hostname, or one machine could become two assets
            ip, name = ip or name, ""
        host = Host(ip=ip, name=props.get("host-fqdn", "") or name)
        yield host, None
        for item in report_host.iterfind("ReportItem"):
            port, protocol = item.get("port", "0"), item.get("protocol", "")
            address = host.name or host.ip
            vector = _text(item, "cvss3_vector")
            yield (
                host,
                {
                    "title": item.get("pluginName", "") or f"Nessus plugin {item.get('pluginID', '')}",
                    "severity": NESSUS_SEVERITY.get(item.get("severity", "0"), "info"),
                    "vector": vector.replace("CVSS:3.0/", "CVSS:3.1/", 1),
                    "description": _text(item, "description") or _text(item, "synopsis"),
                    "recommendation": _text(item, "solution"),
                    "technical": f"Nessus plugin {item.get('pluginID', '')}, port {port}/{protocol}.",
                    "poc": _fenced(_text(item, "plugin_output")),
                    "endpoint": f"{address}:{port}/{protocol}" if port != "0" else address,
                    "asset": [host.ip, host.name],
                    "cwe": _text(item, "cwe"),
                    "references": _links(_text(item, "see_also")),
                },
            )


def _burp(data: bytes):
    for item in _elements(data, "issue"):
        host_el = item.find("host")
        url = (host_el.text or "").strip() if host_el is not None else ""
        ip = (host_el.get("ip", "") if host_el is not None else "").strip()
        host = Host(ip=ip, name=urlsplit(url).hostname or "", url=url)
        if _is_ip(host.name):
            host.ip, host.name = host.ip or host.name, ""
        request = ""
        sent = item.find("requestresponse/request")
        if sent is not None and sent.text:
            request = sent.text
            if sent.get("base64") == "true":
                try:
                    request = base64.b64decode(request, validate=False).decode("utf-8", "replace")
                except (binascii.Error, ValueError):
                    request = ""
        path = _text(item, "path")
        cwe = CWE_RE.search(_text(item, "vulnerabilityClassifications"))
        yield (
            host,
            {
                "title": _text(item, "name"),
                "severity": BURP_SEVERITY.get(_text(item, "severity").lower(), "info"),
                "vector": "",
                "description": _plain(f"{_text(item, 'issueBackground')}\n\n{_text(item, 'issueDetail')}"),
                "recommendation": _plain(
                    f"{_text(item, 'remediationBackground')}\n\n{_text(item, 'remediationDetail')}"
                ),
                "technical": f"Burp confidence: {_text(item, 'confidence') or 'not stated'}.",
                "poc": _fenced(request),
                "endpoint": url.rstrip("/") + path,
                "asset": [url, ip],
                "cwe": cwe.group(1) if cwe else "",
                "references": _links(_text(item, "references")),
            },
        )


def _nmap(data: bytes):
    for item in _elements(data, "host"):
        status = item.find("status")
        if status is not None and status.get("state") != "up":
            continue
        ip = next((a.get("addr", "") for a in item.iterfind("address") if a.get("addrtype") in ("ipv4", "ipv6")), "")
        name = next((h.get("name", "") for h in item.iterfind("hostnames/hostname")), "")
        ports = [
            f"{p.get('portid')}/{p.get('protocol')}"
            for p in item.iterfind("ports/port")
            if (state := p.find("state")) is not None and state.get("state") == "open"
        ]
        yield Host(ip=ip, name=name, ports=", ".join(ports)[:2000]), None


def _zap_alert(host: Host, base_url: str, alert: dict) -> tuple[Host, dict]:
    instances = alert.get("instances") or []
    endpoint = ((instances[0].get("uri") or "") if instances else "") or base_url
    cwe = str(alert.get("cweid", "") or "").strip()
    return (
        host,
        {
            "title": alert.get("alert", "") or alert.get("name", ""),
            "severity": ZAP_SEVERITY.get(str(alert.get("riskcode", "")), "info"),
            "vector": "",
            "description": _plain(alert.get("desc", "") or ""),
            "recommendation": _plain(alert.get("solution", "") or ""),
            "technical": f"ZAP confidence: {alert.get('confidence', '') or 'not stated'}.",
            "poc": _fenced(alert.get("otherinfo", "") or ""),
            "endpoint": endpoint[:500],
            "asset": [host.ip, host.name, host.url],
            "cwe": cwe if cwe.isdigit() else "",
            "references": _links(_plain(alert.get("reference", "") or "")),
        },
    )


def _zap_site_host(name: str, host_attr: str) -> tuple[Host, str]:
    base_url = name if "://" in name else ""
    ip = host_attr if _is_ip(host_attr) else ""
    return Host(ip=ip, name="" if ip else host_attr, url=base_url), base_url


def _zap_json(sites: list):
    for site in sites:
        host, base_url = _zap_site_host(str(site.get("@name", "")), str(site.get("@host", "")))
        for alert in site.get("alerts") or []:
            yield _zap_alert(host, base_url, alert)


def _zap_xml(data: bytes):
    for site in _elements(data, "site"):
        host, base_url = _zap_site_host(site.get("name", ""), site.get("host", ""))
        for item in site.iterfind("alerts/alertitem"):
            alert = {
                "alert": _text(item, "alert"), "name": _text(item, "name"), "riskcode": _text(item, "riskcode"),
                "confidence": _text(item, "confidence"), "desc": _text(item, "desc"),
                "solution": _text(item, "solution"), "otherinfo": _text(item, "otherinfo"),
                "reference": _text(item, "reference"), "cweid": _text(item, "cweid"),
                "instances": [{"uri": _text(inst, "uri")} for inst in item.iterfind("instances/instance")],
            }  # fmt: skip
            yield _zap_alert(host, base_url, alert)


def _nuclei_item(item: dict):
    info = item.get("info") or {}
    host_raw = str(item.get("host", "") or item.get("matched-at", "") or "")
    ip, name, url = "", "", ""
    if "://" in host_raw:
        url, name = host_raw, urlsplit(host_raw).hostname or ""
    elif _is_ip(host_raw):
        ip = host_raw
    else:
        name = host_raw
    host = Host(ip=ip or str(item.get("ip", "") or ""), name=name, url=url)
    references = info.get("reference") or []
    if isinstance(references, str):
        references = [references]
    cwe_ids = (info.get("classification") or {}).get("cwe-id") or []
    cwe_match = CWE_RE.search(str(cwe_ids[0])) if cwe_ids else None
    severity = str(info.get("severity", "")).lower()
    endpoint = str(item.get("matched-at", "") or host_raw)
    yield (
        host,
        {
            "title": info.get("name", "") or str(item.get("template-id", "")),
            "severity": severity if severity in NUCLEI_SEVERITIES else "info",
            "vector": "",
            "description": info.get("description", "") or "",
            "recommendation": info.get("remediation", "") or "",
            "technical": f"Nuclei template: {item.get('template-id', '')}.",
            "poc": _fenced(str(item.get("curl-command", "") or "\n".join(item.get("extracted-results") or []))),
            "endpoint": endpoint[:500],
            "asset": [host.ip, host.name, host.url],
            "cwe": cwe_match.group(1) if cwe_match else "",
            "references": [r for r in references if isinstance(r, str)][:20],
        },
    )


def _looks_like_nuclei(item) -> bool:
    return isinstance(item, dict) and ("template-id" in item or "info" in item)


def _sniff_json_reader(data: bytes) -> str:
    """"zap" for a ZAP JSON report, "nuclei" for anything else (a lone bad line still fails inside _json)."""
    try:
        parsed = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "nuclei"
    return "zap" if isinstance(parsed, dict) and isinstance(parsed.get("site"), list) else "nuclei"


def _json(data: bytes):
    """Nuclei (one JSON object per line, or a JSON array) or an OWASP ZAP JSON report (one object, a "site" list)."""
    not_recognised = ParseError("This is not a recognised Nuclei or ZAP JSON scan.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ParseError("The file is not UTF-8 text.") from None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        if isinstance(parsed.get("site"), list):
            yield from _zap_json(parsed["site"])
            return
        if _looks_like_nuclei(parsed):
            yield from _nuclei_item(parsed)
            return
        raise not_recognised
    if isinstance(parsed, list):
        if not all(_looks_like_nuclei(i) for i in parsed):
            raise not_recognised
        for item in parsed:
            yield from _nuclei_item(item)
        return
    if parsed is not None:
        raise not_recognised
    for line_no, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            raise ParseError(f"The file is not valid JSON near line {line_no}.") from None
        if not _looks_like_nuclei(item):
            raise ParseError(f"Line {line_no} is not a recognised Nuclei result.")
        yield from _nuclei_item(item)


def _finding_row(issue: dict, known_cwes: set[int]) -> list[str]:
    vector = issue["vector"][:200]
    if vector:
        try:
            cvss.score_vector(vector)
        except cvss.InvalidVector:
            vector = ""
    cwe = issue["cwe"] if issue["cwe"].isdigit() and int(issue["cwe"]) in known_cwes else ""
    return [
        issue["title"][:200],
        "" if vector else issue["severity"],  # the vector decides the severity, so the two cannot disagree
        vector,
        issue["description"][:TEXT_LIMIT],
        issue["recommendation"][:TEXT_LIMIT],
        issue["technical"],
        issue["poc"],
        issue["endpoint"][:500],
        "; ".join(a for a in dict.fromkeys(issue["asset"]) if a),
        f"CWE-{cwe}" if cwe else "",
        "\n".join(issue["references"]),
    ]


def _asset_row(host: Host) -> list[str]:
    name = (host.name or host.ip or host.url)[:160]
    kind = "web_app" if host.url else "host"
    return [name, kind, host.ip, host.name, host.url, host.ports]
