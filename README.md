# RedShadow

![RedShadow Social Preview](docs/brand/social-preview.png)

**Offensive Security, Under Control.**

**Website:** https://theshadowconn.github.io/RedShadow/

[![CI](https://github.com/TheShadowConn/RedShadow/actions/workflows/ci.yml/badge.svg)](https://github.com/TheShadowConn/RedShadow/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-b10f27.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/TheShadowConn/RedShadow?color=ef233c)](https://github.com/TheShadowConn/RedShadow/releases)
[![Self-hosted](https://img.shields.io/badge/self--hosted-Docker%20Compose-1f3038.svg)](#quick-start)

**RedShadow is an open-source pentest management platform.** Plan engagements, record findings with CVSS and evidence, assign fixes, **retest and verify** them, keep a tamper-evident audit trail, and hand clients a professional PDF report. Self-hosted with one command: `docker compose up`.

It is built for the people in a real penetration test: the **lead who runs the engagement**, the **testers** who find issues, the **remediation owners** who fix them, and **external vendors** who contribute their own findings. Everyone sees only the work they are meant to see.

> Looking for a pentest reporting tool, a findings tracker or a self-hosted alternative to spreadsheets and heavyweight vulnerability managers? RedShadow focuses on the engagement from scoping to a *verified* fix.

## See it

![RedShadow in action: dashboard, engagement, finding, verification, retest and audit](docs/brand/demo.gif)

| Dashboard | Finding awaiting verification |
|---|---|
| ![Dashboard](docs/manual/shots/02-admin-dashboard.png) | ![Finding](docs/manual/shots/17-finding-detail.png) |
| **Retest round** | **Audit log with verified chain** |
| ![Retest](docs/manual/shots/20-retest-pass.png) | ![Audit](docs/manual/shots/09-audit.png) |

<details>
<summary>More screens</summary>

| | |
|---|---|
| ![Engagement](docs/manual/shots/04-engagement-overview.png) | ![Calendar](docs/manual/shots/12-calendar.png) |
| ![Import check](docs/manual/shots/23-import-check.png) | ![New report](docs/manual/shots/13-new-report.png) |
| ![Remediation queue](docs/manual/shots/24-remediation-queue.png) | ![Vendor dashboard](docs/manual/shots/27-vendor-dashboard.png) |
| ![Roles](docs/manual/shots/08-roles.png) | ![Mobile](docs/manual/shots/30-mobile.jpg) |

</details>

All screens show fictional demo data.

## Why RedShadow

| | Spreadsheets and documents | General vulnerability managers | **RedShadow** |
|---|---|---|---|
| Built around the pentest engagement | Manual | Often product or scan centred | **Yes**: scope, team, rules of engagement, calendar |
| Verified fixes with a written reason | Manual | Varies | **Yes**: retest rounds, pass and fail, reopen |
| Outside testers see only their own work | No | Varies | **Yes**: External Vendor role with own-findings scope |
| Tamper-evident history | No | Varies | **Yes**: hash-chained, database-enforced audit log |
| Client PDF in your style | Copy and paste | Varies | **Yes**: client and internal editions, template editor |
| Runs on your own hardware | Yes | Varies | **Yes**: Docker Compose, no cloud account |

The comparison is general. Check any tool against your own needs.

## Features

- **Engagements and scope**: organisations, assets, teams, rules of engagement, status machine and a calendar with drag-to-reschedule.
- **Findings**: CVSS 3.1 and 4.0 scoring, CWE picker, templates, evidence upload with safe file handling, notes and a full timeline.
- **Remediation and verification**: assignment, SLA due dates, remediation queue, retest rounds, verification with required notes, risk acceptance, automatic reopen on expiry.
- **Import and export**: CSV import with column mapping, validation, duplicate detection and safe transactions; Nessus, Burp and Nmap import; CSV export of findings and assets.
- **Departments**: assign assets to teams and see open, overdue and risk-accepted findings per department.
- **Backup and restore**: one encrypted file from the app, restored into a fresh installation.
- **Reports**: client-facing and internal PDFs with covers, document control, charts and a styled template editor.
- **Access control**: four roles (Super Admin, Pentester, Remediation Owner, External Vendor), custom roles, and object-level scoping enforced on the server.
- **Audit**: hash-chained, append-only log enforced by the database, verified nightly and on demand.
- **Security**: Argon2, TOTP two-step verification, session controls, rate limits, hardened containers.

## Assets and imports

Group assets by department: add departments to many assets at once, rename, merge or delete them, and filter the list to count what one team has onboarded.

Assets can have several identifiers (IP address, hostname, domain, URL ...). Each identifier belongs to one asset per organisation, so the same system is never created twice. Import assets from CSV without onboarding them first: rows are matched by identifier, new assets arrive not onboarded, and a Super Admin onboards them later. Failed or partly failed imports can be corrected and re-uploaded into the same import, retried, or deleted, and deactivated users can be deleted with safeguards.

## Engagements, notifications and accounts (1.3.0)

Engagements have a required lead that a Super Admin can change at any time, can be cloned, archived (read-only, reversible) or deleted (separate Super Admin action, soft delete, audited, restorable from the Deleted view). A bell in the header lists assignments, status changes, due dates and overdue findings; users choose what they receive, and email is opt-in and off unless the server sets `EMAIL_HOST`. Users can sign out everywhere and are warned before an idle session ends. The severity scale (Critical 9.0 to 10.0, High 7.0 to 8.9, Medium 4.0 to 6.9, Low 0.1 to 3.9, Info 0.0) is shown where severity is chosen. The user manual has a chapter on the whole workflow from organisation to closed engagement.

## New in 1.5

### Backup and restore (1.5.2)

A Super Admin downloads the whole installation (data, uploads, audit log) as one passphrase-encrypted file from **Backup and restore**, and restores it into a new, empty installation of the same version. Two-step sign-in keeps working after the move.

### Asset export and fixes (1.5.1)

Export the asset list as CSV, following your filters, in a form that can be imported again. Notification email can be enabled with `docker-compose.email.yml`.

### Departments and scanner import (1.5.0)

- **Asset tags as departments**: choose an existing tag or create one; tags show in the asset list, the engagement scope and the import preview, and the CSV template has a `Tags` column.
- **Departments page**: open, overdue and risk-accepted findings per tag, with a matching report filter.
- **Scanner import**: Nessus and Burp results become draft findings; Nmap, Nessus and Burp hosts can be imported as assets.

## Quick start

Requirements: Docker with Compose v2.

```bash
git clone https://github.com/TheShadowConn/RedShadow.git
cd RedShadow
docker compose up --build -d --wait
docker compose logs migrate | grep -A3 "FIRST LOGIN"   # first admin password, shown once
```

Open https://localhost (self-signed certificate) and sign in as `admin@redshadow.local`. You must change the password and enrol two-step verification at the first sign-in. Copy `.env.example` to `.env` to change ports, hosts and limits.

> Never run `docker compose down -v` on a real installation: it deletes the database, uploads and secrets.

## How it works

Nginx in front, a Django REST API behind it, PostgreSQL for data, Redis and Celery for background jobs, a React app for the interface. The containers start in a safe order and only Nginx is exposed. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the [ADRs](docs/adr).

## Documentation

- **User and workflow manual (PDF)**: [docs/manual/RedShadow-User-Manual.pdf](docs/manual/RedShadow-User-Manual.pdf). Rebuild with `make manual`.
- Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/BLUEPRINT.md](docs/BLUEPRINT.md), [docs/adr](docs/adr)
- Operations: [docs/DOCKER_SETUP.md](docs/DOCKER_SETUP.md), [docs/BACKUP_RESTORE.md](docs/BACKUP_RESTORE.md), [docs/RUNBOOKS.md](docs/RUNBOOKS.md)
- Security: [docs/SECURITY.md](docs/SECURITY.md), [docs/ASVS_L2_CHECKLIST.md](docs/ASVS_L2_CHECKLIST.md), [SECURITY.md](SECURITY.md)
- Permissions: [docs/RBAC_PERMISSION_MATRIX.md](docs/RBAC_PERMISSION_MATRIX.md)
- Engagement lifecycle and notifications: [docs/adr/0022-engagement-lifecycle-and-notifications.md](docs/adr/0022-engagement-lifecycle-and-notifications.md), [docs/API.md](docs/API.md), OpenAPI schema `docs/openapi.json` (`make schema`)
- Assets, identifiers, imports and deleting users: [docs/ASSETS_AND_IMPORTS.md](docs/ASSETS_AND_IMPORTS.md), [docs/SCHEMA.md](docs/SCHEMA.md), [docs/API.md](docs/API.md)
- Roadmap: [docs/ROADMAP.md](docs/ROADMAP.md)

## Status

Version 1.5.2. The backend has more than 1,100 automated tests, and the stack has a smoke test and a backup and restore drill. Scanner import is tested with sample files, not with exports from every scanner version. An OWASP ZAP scan has not been run yet. Please report vulnerabilities privately: see [SECURITY.md](SECURITY.md).

## Contribute

Ideas, bug reports and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the issues labelled **good first issue**, or open a discussion. Please star the repo if RedShadow is useful to you, it helps others find it.

```bash
make test     # backend tests against real Postgres and Redis
make lint     # ruff
make smoke    # stack checks
```

## License and brand

The code is licensed under the **Apache License 2.0** ([LICENSE](LICENSE), [NOTICE](NOTICE)). Third-party components: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

**RedShadow**, **Shadowconn**, their logos and the tagline are reserved brand assets and are **not** covered by the Apache license. Forks must use their own name and logos. See [TRADEMARKS.md](TRADEMARKS.md).

Built by [Shadowconn](https://github.com/TheShadowConn).
