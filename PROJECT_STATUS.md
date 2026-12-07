# RedShadow project status

Updated: 2026-12-07.

## Remediation filter row alignment + full QA suite pass (2026-12-07)

Remediation tab: the severity checkboxes (inside a `<fieldset>` with a legend) and the "Assigned to me" checkbox were vertically centered against each other in the filter row — different box heights meant their checkboxes didn't line up. Filter row switched from `items-center` to `items-end` (`frontend/src/features/remediation/QueueView.tsx`), PR #31, merged.

Full click-through QA pass across every nav page and every role (Super Admin, Pentester, Remediation, External Vendor, System Owner), plus the create → publish → assign → remediate → verify → close finding lifecycle end to end (audit trail, notifications and RBAC scoping all confirmed correct in both directions). One real bug found and fixed: publishing a finding with unreviewed import gaps correctly fails server-side with a clear message, but the UI replaced every 409 on that action with a hardcoded "Someone else changed this finding" message, hiding the real, actionable reason — now shows the server's actual message (`frontend/src/features/findings/FindingPage.tsx`), branch `fix/finding-conflict-error-message`, PR pending (push blocked by this session's own tool classifier, not a code issue).

## Compose project-name reverted back to `redshadow` (PR #30, merged, 2026-12-07)

The `redshadow-oss` rename in PR #27 broke in-place upgrades: it changes the Compose volume prefix, so an existing deployment's `redshadow_pgdata`/`redshadow_secrets`/`redshadow_media` are silently orphaned and the app starts against fresh, empty volumes with no error. `name:` is back to `redshadow`. The sibling-checkout collision PR #27 was fixing should be handled per-deployment with a local (gitignored) `.env` `COMPOSE_PROJECT_NAME` override instead of changing the shipped default. On an install already stuck on empty `redshadow-oss_*` volumes: `docker compose down -v`, pull this fix, `docker compose up -d --build` reattaches to the original volumes and migrates forward cleanly (the orphaned volumes' own secrets already match their own data, so no manual password/MFA-key reconciliation is needed).

## Release 1.6.0, manual update, Compose project-name fix, site backups (2026-12-07)

Release 1.6.0 (PR #26 feat/sso-smtp-admin-quickstart, PR #27 release/1.6.0, tag `v1.6.0`): single sign-on, Administration page (TLS/SSO/email status), in-app quick start — see the section below for detail. `docs/manual/RedShadow-User-Manual.pdf` updated for all three features plus a 1.6.0 revision-history line (PR #28). `docker-compose.yml`'s Compose project `name:` changed `redshadow` → `redshadow-oss` in the same PR, after it collided with a sibling `../RedShadow` dev checkout sharing the default name and briefly recreated that stack's live `db` container. The live Pages site and the never-committed pre-redesign "Old Site" were both snapshotted to `site-backups/` (outside `site/`, excluded from `pages.yml`'s publish path) in PR #29 (merged), ahead of a planned redesign.

## Single sign-on, SMTP and TLS status, in-app quick start (2026-12-07)

- **Single sign-on (OIDC)**, alongside password sign-in: `apps/accounts/oidc.py` matches the IdP's `email` claim to an existing, active user and never provisions an account. Off by default (`OIDC_RP_CLIENT_ID` empty).
- **Administration page** (`/administration`, Super Admin only): live TLS certificate status (mode, subject, issuer, expiry) with instructions for swapping in a company-issued certificate; live SSO status with the endpoints and redirect URI to give an IdP; live SMTP status with instructions for configuring it. Nothing secret (client secret, SMTP password) is ever returned by its `GET /api/v1/system/tls-sso` endpoint, only whether each is configured.
- **In-app quick start**: a "?" header button opens a 5-step onboarding modal, shown automatically once per browser on first login.
- **Remediation assignment email**: branded HTML+text email sent when a user is added to an engagement with the Remediation role, with finding counts by severity and a login link.

Checks: 1176 backend tests pass, ruff clean, `tsc --noEmit` clean, production build ok.

Updated: 2026-11-13. Development is local only (no Git repository, by user decision).

| Phase | Scope | Status |
|---|---|---|
| 0 | Architecture blueprint (`docs/BLUEPRINT.md`) | Done, approved |
| 1 | Docker infrastructure, database, skeletons | Done |
| 2 | Auth, users, RBAC, audit core, app shell | **Implemented, awaiting your review** |
| 3 | Organisations, assets, engagements, attachments | 3A, 3B and 3C done, awaiting your review |
| 4 | Findings and evidence | 4A, 4B and 4C done, awaiting your review |
| 5 | Remediation workflow and SLA | 5A, 5B and 5C done, awaiting your review |
| 6 | Audit explorer and integrity | 6A and 6B done, awaiting your review |
| 7 | Calendar and scheduling | Done (backend and screens), awaiting your review |
| 8 | CSV import and export | Done (backend and screens), awaiting your review |
| 9 | PDF reporting | Done (backend and screens), awaiting your review |
| 10 | Dashboards | Done (backend and screens), awaiting your review |
| 11 | Mobile and design refinement | Done, awaiting your review |
| 12 | Security testing and hardening | Done (ZAP scan not run), awaiting your review |

## Release 1.3.0: engagement lifecycle, notifications, account hygiene (2026-11-19)

- Engagement delete (Super Admin, soft, typed confirmation, audited), restore, clone; lead required and changeable; Add myself on the Team tab.
- External Vendor isolation re-audited across every route (no leak found); sweep tests added.
- Notifications: bell, own-rows API, due-soon and overdue sweeps, mute groups, opt-in email, daily prune.
- Sign out everywhere, idle warning, users-without-MFA filter.
- Severity and CVSS bands shown in the UI and the manual; simpler five-column asset template; import screen spacing and wrapping fixed; Administration dashboard shows total engagement cost.
- Manual chapter 15 states the full workflow. OpenAPI schema generated with `make schema`. Backup drill extended (finding and note append-only check; not yet run end to end).
- Not done: Playwright smoke tests, typed frontend client, full 390 px and light-theme pass. Details: ADR-0022 and the release notes.

## Assets, identifiers, import management and user deletion (2026-11-18)

- Assets page, many identifiers per asset (normalised, one owner per organisation), merge, delete, bulk archive, onboarding.
- Asset CSV import matched by identifier, created not onboarded. Corrected-file re-upload, retry, history and deletion of failed imports for both import kinds.
- User deletion (remove or anonymise) with confirmation and safeguards.
- Identifiers shown in the engagement scope list and PDF reports.
- Details: `docs/ASSETS_AND_IMPORTS.md`, `docs/SCHEMA.md`, `docs/API.md`, ADR-0018 to 0021.

## Phase 11 and 12 results (2026-11-13): design refinement, security and hardening

**Phase 11**
- **Audit method:** a scripted Chromium (Playwright) with axe-core visited every screen for Super Admin, Pentester and Remediation (17 to 21 routes each) at 390, 768, 1024 and 1440 px in light and dark. It checked serious and critical axe violations, horizontal overflow, touch targets, error text and console errors, and kept screenshots. Final run: Super Admin 136 pages, 0 issues; Pentester and Remediation only the expected 403 responses when opening pages they have no right to by address.
- **Fixed from the audit:** accessible names on the phone bottom bar and severity links, a missing label on the editor text areas (invalid id), calendar grid roles, a tablet table overflow on Engagements (cards now below 1024 px), small targets (buttons 44 px below 1024 px and on touch, check boxes and radios 24 px), colour contrast of the High and Medium severity colours and the request id line, the sidebar header squeezed when the menu got long.
- **New:** global search (Ctrl or Cmd K, or `/`) over pages, findings, engagements and organisations, with keyboard use and a combobox pattern; keyboard shortcut list on the Account page; route-level code splitting: main script 720 KB to 445 KB (139 KB gzip), every page a separate chunk; dashboards link to filtered lists.
- Budget kept: main script under 150 KB gzip, each page chunk under 60 KB gzip.

**Phase 12**
- **Scans:** `pip-audit` found 44 advisories (Pillow 12.3, WeasyPrint 69); raised to Pillow 13 and WeasyPrint 70, full suite green, now 0. `npm audit` 0. `bandit` no high findings, mediums reviewed and annotated. **OWASP ZAP baseline not run** (about 1 GB image; you gave no preference). `docs/ASVS_L2_CHECKLIST.md` lists each chapter with evidence and the gaps.
- **Hardening:** images pinned by digest; database and Redis moved to read-only with dropped capabilities; memory and process limits on all services; nginx sign-in rate limit (checked: 429 after the burst); COOP and CORP headers. Verified on a fresh throwaway project with empty volumes (`docker compose up --build`), then removed with its own volumes.
- **Drills:** `make drill` now also checks the finding-note append-only trigger and the default report template after restore; passed. The upgrade path is documented in `docs/RUNBOOKS.md`; the real stack was upgraded in place on its data volume (smoke checks that data survives restart and rebuild).
- **Docs:** `docs/RUNBOOKS.md` (start, upgrade, backup, secrets, lock-out, audit chain, reports, LAN, throwaway projects), `docs/ASVS_L2_CHECKLIST.md`, `SECURITY.md` hardening section.

**Checks:** 756 backend tests pass, ruff clean, `tsc` clean, production build ok, `make smoke` 34/34, `make drill` passed, real stack rebuilt and healthy (8 containers incl. `reports-worker`).
- **Not done or not verified:** ZAP baseline; the built-in browser pane still refused the local site, so screenshots came from Playwright (3 roles at 4 widths and 2 themes, but only looked at by eye for a few pages); no screen-reader test; the audit checks pages in their loaded state, not every dialog; a 500-finding report was not timed; upgrade N to N+1 with data is documented, not scripted.

## Phase 9 and 10 results (2026-11-13): PDF reports and dashboards

**Phase 9: reports** (new app `apps/reports`, migration `reports` 0001 seeds the default template "RedShadow standard"; ADR-0006)
- Endpoints: `POST/GET /reports`, `GET /reports/{id}`, `GET /reports/{id}/download`; `GET/POST /report-templates`, `PATCH/DELETE /report-templates/{id}`, `GET/POST/DELETE /report-templates/{id}/logo`. PDF needs `reports.generate_pdf`; CSV needs `reports.view` and `exports.csv`; templates are admin only (`reports.manage_templates`) but readable by anyone who can make reports.
- PDF: WeasyPrint in a new `reports-worker` container (queue `reports`, 1 GB limit, 120 s). Design: dark full-bleed cover with accent bar, classification pill, overall risk posture; contents page with page numbers; document control; executive summary (risk card, severity tiles, what needs attention first); engagement overview and team; scope and assets; methodology and rating scale with SLA days; findings table; severity and status distribution (SVG bars, stacked strip, severity by status matrix); one page-start per finding (severity-coloured stripe, meta row, location, CVSS vector, description, evidence images, recommendation, references, risk acceptance, remediation history); remediation roadmap grouped by due date; retest results; appendix. Running header and footer with page counters. Geist fonts bundled; the structure follows public pentest report guidance (executive summary, scope, methodology, risk summary, consistent finding layout, remediation roadmap, retest status).
- Audience: client-facing (default) or internal (technical details, proof of concept, technical notes; needs `finding_notes.technical`). Drafts are never included. The report is built from the requester's own finding scope and their rights are re-checked in the worker.
- Template: accent colour, font (Geist or DejaVu Serif), footer, ordered section list (findings required), PNG or JPEG logo (re-encoded). Filters: severities and statuses (default excludes false positive and duplicate). Limits: 500 findings, 3 images per finding, 60 per report, one build at a time per engagement. Files expire after `REPORT_RETENTION_DAYS` (90); daily `reports.cleanup` also fails stuck jobs. Audit: `report.requested`, `report.generated` (filters, counts, SHA-256), `report.downloaded`, `report.failed`, denials.
- Safety: fetcher serves only `data:` URIs and bundled `.woff` files; hostile markdown, raw HTML, CSS `@import` and `file:` URLs tested. Checksum of the downloaded file equals the audit hash (checked through nginx).
- Screens: Reports page and nav item, engagement Reports tab (history, status polling, download), New report dialog (format, audience, template, title, version, classification, severity and status filters), Report styles admin page (colour, font, footer, section order, logo, default, delete).

**Phase 10: dashboards** (new app `apps/dashboards`, no tables; ADR-0017)
- `GET /dashboards/admin|pentester|remediation` (each needs its own `dashboards.*`). Figures: findings by severity and status, open by severity, overdue, due in 7 days, pending verification, drafts, risk acceptances expiring in 30 days, engagements by status with upcoming and in progress, 12-week opened vs closed trend, SLA (on-time share and mean days to close over 90 days), latest audit events (same scope and redaction as the audit explorer), role extras (admin: most critical exposure and audit chain status; pentester: my findings and retest rounds; remediation: closed last 30 days), next due list.
- A test asserts for Super Admin, Pentester, Remediation and an assigned-only member that every count equals the matching list endpoint (findings by status, by severity, open, drafts, overdue and pending verification versus the queues, engagements by status); a second-organisation finding never appears; the admin dashboard stays under 45 queries.
- Screens: Overview is now the role dashboard (tabs when a user holds several): five tiles that link to filtered lists, open-by-severity bars, status strip with legend, 12-week trend line chart with hover and keyboard readout and a table view, next due, upcoming and running engagements, retests, top organisations, recent activity. Charts are in-house SVG and HTML (no Recharts, strict CSP; ADR-0017), severity uses the existing palette with shape and word. The Findings list reads `severity`, `status` and `assigned=me` from the address so tiles can link to it.

**Checks**: 756 backend tests pass (84 new: `tests/test_reports.py` 38, `tests/test_dashboards.py` 13, plus 33 RBAC matrix cases), ruff clean, `tsc --noEmit` clean, production build ok (single chunk now 720 KB: splitting is Phase 11), `make smoke` 34/34, `make drill` passed, real stack rebuilt with the new `reports-worker` (healthy). On a throwaway `rs_qa` stack (removed with its volumes, 0 left) through nginx: Pentester made a client PDF, an internal PDF and a CSV with the real worker, downloads matched their checksums, PDF pages were rendered to images and inspected (cover, contents, summary, tables, finding pages, roadmap); the layout fixes that came from it: executive summary overflow, empty "Detailed findings" page, ref column wrapping, one-line history spilling to a new page. Dashboards were fetched as Super Admin, Pentester (1 of 2 engagements, 403 on the other two) and Remediation (3 assigned findings).
- **Not browser-verified**: the browser pane refused the local test site, so the new screens were not seen in a browser: Reports page and tab, New report dialog, Report styles page (logo upload, section reorder), the dashboards (tiles, charts, hover and keyboard on the trend chart, tabs for Super Admin), dark and light themes, tablet and phone widths, reduced motion, keyboard-only use. Only type checking and API tests cover them.
- Known limits: DOCX export not built; PDF cover logo sits on a white tile; the contents page numbers need two render passes (done automatically); a very large report (500 findings with images) has not been timed in the worker; fonts cover Latin text (other scripts fall back to DejaVu).

## Phase 8 results (2026-11-13): CSV import and export

- **Import wizard** (new app `apps/imports`; migration `imports` 0001 and `findings` 0008): upload, match columns, check rows, import, done. Endpoints: `POST /imports` (multipart: engagement and file), `GET /imports` and `/imports/{id}`, `POST /imports/{id}/mapping` (also starts the check), `GET /imports/{id}/rows?status=` (comma list, paged), `POST /imports/{id}/commit {mode, duplicates}`, `POST /imports/{id}/cancel`, `GET /imports/{id}/errors.csv`, `GET /imports/template.csv`, `GET/DELETE /import-mappings` (own saved mappings). Needs `imports.create` to change anything and `imports.view` to read; scoped to engagements where the caller holds them (Remediation cannot import). Reading, checking and importing run in the worker on the `imports` queue; states: uploaded, parsing, parsed, validating, previewed, importing, completed, failed, cancelled.
- **Parsing**: UTF-8 (with or without BOM) then Windows-1252; comma, semicolon or tab; limits 10 MB, 50,000 rows, 60 columns, 100,000 characters a cell; refuses empty, binary, HTML and duplicate or blank headers; ragged and blank lines handled; nothing is ever evaluated.
- **Checking**: the same rules as creating a finding by hand (title, severity or CVSS vector, CWE list, asset in scope by name or identifier, lengths, ISO dates, http(s) references); severity words such as Informational, Moderate and Crit are understood and any other word can be mapped in the app; errors are stored per row and per field. Duplicates are found inside the file and against existing findings of the engagement (hash of title, asset, endpoint and CWE); a duplicate that points to a finding the viewer cannot see says so without naming it.
- **Import**: always drafts (`source=import`, `import_job` set, reported by the uploader); duplicates skipped by default or imported on request; "all or nothing" is refused while rows have errors and, like "valid rows only", runs in one transaction in chunks of 500 with refs reserved in blocks, so a failure leaves zero findings and the counter unchanged. One summary audit event per import (`import.committed` with counts, first and last ref, file hash) instead of one per finding, because writing 50,000 chained events inside one transaction would not finish in the task time limit. One import can run per engagement at a time; the daily `imports.cleanup` task closes jobs stuck for 30 minutes and deletes uploaded files of finished jobs after 30 days (rows and history stay).
- **Export**: `GET /findings/export.csv` (needs `exports.csv`; same filters as the list; only findings the caller can see, no drafts for Remediation; up to 50,000 rows else 409; formula characters neutralised; filters, row count and SHA-256 written to the audit log). Shared helper `apps/core/csvout.py` now also builds the audit export.
- **Screens**: Imports page (history, New import with engagement, file and template download), the wizard page per job (step bar, progress while the worker runs, column matching with suggestions and saved mappings, preview with counts and a problems filter, severity-word fixer, Change columns, import options, confirm dialog, summary with a problem report), Findings page Export CSV and Import CSV buttons, nav item Imports.
- Your decisions (all yes): drafts only; skip duplicates by default; 10 MB, 50,000 rows, 60 columns; files kept 30 days; Remediation can export (scoped) but not import; done in one go.
- Checks: 672 backend tests pass (96 new in `tests/test_imports.py` and `tests/test_findings_export.py`, including a real 50,000-row import and a forced mid-import failure that rolls back), `make lint` clean, `tsc --noEmit` clean, production build ok, `make smoke` 34/34, `make drill` passed, real stack rebuilt and its worker consumes the `imports` queue.
- Browser-verified on a throwaway `rs_qa` stack (removed with its volumes, 0 left): Pentester uploaded an 8-row CSV (header names guessed correctly), matched columns, checked rows (2 valid, 4 errors, 2 duplicates with a link to the existing finding), fixed a severity word in the app, imported 3 drafts through the real worker (3 imported, 2 skipped, 3 left out, summary and checksum shown), the drafts appear in the findings list with asset, date and mapped severity, the findings export downloaded and was logged with 4 rows and a hash, the phone layout of the history. Bugs found in the pass and fixed: the downloads sent `Accept: text/csv` and got 406 (the API only negotiates JSON), the "Problems" view filtered one page in the browser (now filtered by the server), no way back to the columns and no way to fix unknown severity words.
- Not browser-verified: all-or-nothing in the app, "import duplicates anyway", saved mappings, cancel, the problem-report download, a failed file (HTML, empty), the Remediation view (API tests cover the 403), tablet, light theme, keyboard-only use, reduced motion, a very large file in the browser.

## Phase 7 results (2026-11-13): calendar and scheduling

- Backend (`apps/engagements/scheduling.py`, `scheduling_views.py`): `GET /calendar/events?start=&end=` (needs `calendar.view`; filters client, pentester, status, engagement, mine; window up to 400 days, up to 1,000 events, else 400) goes through `scope_engagements(user, "calendar.view")`, hides archived engagements and, by default, cancelled ones; each event carries client, lead, team, overdue flag, finding counts from `scope_findings` (so a Remediation user counts only their findings) and `conflicts` (team members who sit on another visible open engagement that overlaps). `POST /calendar/events/{id}/reschedule` (needs `engagements.schedule`, Super Admin only; 403 for others, 404 unknown) takes `{start_date, end_date, version, dry_run}`: row lock, version check (409), date order (400), archived (409), completed or cancelled (409), audit event `engagement.rescheduled` with old and new dates and any double-booked people. `dry_run` checks everything and saves nothing. Double-booking warns and never blocks. Conflict hints only name engagements the caller can see.
- Screens (`features/calendar/`): Calendar page (`/calendar`, nav for `calendar.view`) with Month, Week and List views (phones default to List), Today and previous and next, filters in the URL (a bottom sheet on phones), status colours with icons and text (never colour alone), a legend, an event card (facts, team, finding counts, double-booking note, Open engagement, Change dates). Super Admin drags a bar to move it or an end to resize it (mouse and pen; Escape cancels), which opens a Change dates dialog that shows the double-booking warning before saving; Change dates from the event card is the keyboard and touch route. Other roles get no drag. Engagement page has "Open in calendar".
- Library decision: FullCalendar (MIT, as the blueprint planned) was installed and removed again. The nginx CSP is `style-src 'self'` and FullCalendar injects styles at runtime, so it would be blocked, and weakening the CSP for a calendar is not worth it. Engagements are whole-day ranges, so the month and week grids with spanning bars are built with the existing components. No new dependency.
- Your decisions: only Super Admin moves engagements (matches the permission matrix); the warning never blocks; completed engagements show, cancelled ones only when the status filter includes them; backend and screens done together.
- Checks: 576 backend tests pass (38 new in `tests/test_calendar.py`), `make lint` clean, `tsc --noEmit` clean, production build ok, `make smoke` 34/34, `make drill` passed, real stack rebuilt.
- Browser-verified on a throwaway `rs_qa` stack (removed with its volumes, 0 left): Super Admin month view with status colours, overdue and double-booking icons; a real drag of a bar two days later, the Change dates dialog with the double-booking warning, Save, and the bar moved; the event card; week view; list view on a 390 px phone (default there); Pentester sees only their two engagements, conflict icons, and a drag does nothing; dark theme throughout. Fixes from the pass: text selection during drag (`select-none`), the drag hint moved off the phone layout.
- Not browser-verified: resize by dragging an end, dragging across weeks, the 409 stale-version path in the dialog, Change dates from the card, Remediation view, tablet width, light theme, keyboard-only use, reduced motion in practice, a month with many overlapping bars.

## Phase 6B results (2026-11-13): audit screens

- **Audit page** (`/audit`, in the nav for anyone with `audit.view_engagement`; Super Admin has more): filters (engagement, person, action, kind of record, outcome, from, to) held in the URL so a view can be shared, a bottom sheet on phones; rows are a table from 1024 px and cards below; denied and failed events are marked; "Load older events" pages by cursor. Action codes read as words ("Finding: false positive"); the raw code is in the drawer.
- **Event drawer**: when, who, record, engagement, action code, request id, and for Super Admin the IP address and hash; a Before and After card per changed field (redacted values show "Hidden", long text has Show more); buttons "Show this record's history" and "Show this request" set the filters.
- **Super Admin only**: an integrity panel (intact with the count and time, or broken with the first bad event and reason, or "could not run"), Verify now with progress polling, a red banner across the whole app while the last finished check failed, and an Export CSV dialog that shows the active filters, downloads the file and shows the server's message if it is refused (for example more than 50,000 events).
- Checks: `tsc --noEmit` clean, production build ok, `make lint` clean, 538 backend tests pass, `make smoke` 34/34 on the rebuilt real stack.
- Browser-verified on a throwaway `rs_qa` stack (removed with its volumes, 0 left): Super Admin on a phone-width pane and at 1440 in the dark theme (page, Verify now showing "Chain intact. 12 events verified", drawer with before and after, record history filter in the URL, export request recorded as `audit.exported` with 3 rows and a hash), a real tamper by editing one event in the database as the DB admin, then Verify now turned the panel and the banner red with "First bad event: #4"; Pentester (only the Acme engagement, no platform events, no integrity panel, banner or export). Fixed from the pass: missing full stop after the failure reason.
- Not browser-verified: the Remediation view of the page, tablet width, light theme, the export refusal message, "Show this request", keyboard-only use, reduced motion in practice, the audit page with very large result sets.

## Phase 6A results (2026-11-13): audit explorer and integrity (backend)

- Scoped reads: `apps/audit/selectors.py` `scope_audit` is the only way audit rows are read. Super Admin (`audit.view_all`) sees everything, including platform events with no engagement. Others see only engagements where they hold `audit.view_engagement`, never platform events. Where a user lacks `findings.view_draft`, finding events show only for findings they can see and only from the publish event on, evidence events are hidden, and without `finding_notes.technical` technical-note events are hidden (same rules as the history tabs).
- Explorer: `GET /audit/events` (filters: actor, engagement, entity_type, entity_id, action exact, list or `prefix*`, outcome, from, to, request_id; newest first, keyset paging with `before` and `page_size` up to 200, bad values 400), `GET /audit/events/{id}` (404 outside scope), `GET /audit/facets` (filter lists limited to what the caller can see). IP, user agent and hashes are shown to Super Admin only.
- Integrity: `IntegrityCheck` table (migration 0003); `POST /audit/verify` starts a run (one at a time, a recent unfinished run is reused, a stale one is closed as error); `GET /audit/integrity` returns the newest and last finished run and a `broken` flag. Both need `audit.verify_integrity` (Super Admin). Celery task `audit.verify_integrity` runs nightly (maintenance queue) and on demand. A break writes `audit.integrity_failed` once per distinct break. A check that cannot run is stored as `error`, never as ok.
- Export: `GET /audit/export` (needs `audit.export`, Super Admin) returns a CSV of the filtered events, capped at 50,000 (409 above). Cells starting with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe. The filters, row count and the file's SHA-256 are written to the audit log (`audit.exported`). Deviation from the plan: the file is built in a temporary file and returned directly, not stored and downloaded later from a background job, to avoid new file storage and download plumbing; the cap keeps it small.
- Checks: 538 backend tests pass (51 new in `tests/test_audit_explorer.py` plus matrix rows), `make lint` clean, `make smoke` 34/34, `make drill` passed, real stack rebuilt, one live run of the check on the real log.
- Not in 6A: the Audit page, the diff drawer, the integrity panel and banner, the export dialog (6B).

## Phase 5C results (2026-11-13): remediation and verification screens

- Pages: **Remediation** (`/remediation`, needs `remediation.update_status`): status strip (open, in progress, reopened, overdue, each a filter), filters (a bottom sheet on phones), rows with SLA badge and one-tap **Start work** or **Submit for verification**. **Verification** (`/verification`, needs `findings.verify`): longest-waiting first, Verify and Fail per row, tick findings of one engagement and **Request retest**. **Retests** (`/retests`, `/retests/:id`): rounds with counts; the assigned assessor gets Pass and Fail per item, the requester or Super Admin gets Reassign and Cancel round; everyone else reads. Fixers (can start work, cannot create findings) land on `/remediation` after sign-in and get Fixes, Findings and Retests in the phone bar.
- Finding page: the old publish, false-positive and duplicate buttons are replaced by one action bar built from the API's `allowed_transitions`, with one dialog (`MoveDialog`) for every move that needs a note, an expiry date (risk acceptance, 365 days max) or an original finding. Moves with no note (publish, start, pause) are one tap. Sticky bottom bar and "More actions" sheet on phones. New **Timeline** tab (activity plus a form for Fix deployed, Mitigated, Comment, with optional linked evidence), SLA badge and due, verified, closed dates in the header and side panel, risk-acceptance banner, and a notice linking the open retest round.
- Backend addition for the retest dialog: `GET /retest-rounds/assessors?engagement=ID` (needs `retests.create`) lists active people who can record results and verify on that engagement, because pentesters cannot list users. 487 backend tests pass (5 new).
- Quick actions decision: moves that need no note are one tap with no dialog; moves that need a note always open the dialog.
- Checks: `tsc --noEmit` clean, production build ok, `make lint` clean, `make smoke` 34/34 on the rebuilt real stack.
- Browser-verified on a throwaway `rs_qa` stack (removed with its volumes, 0 left): Remediation user (landing on the queue, Start work, Submit dialog, counts update, finding page with PoC and technical details, Timeline entry, phone bar); Pentester (verification queue, assessor list excludes the Remediation user, request retest, round page without Pass or Fail for the requester); assessor (Pass dialog, round moves to In progress with the note and name); Super Admin (queue, Accept risk dialog with date, banner after); desktop 1440, tablet 768 and phone widths; dark theme. Fixes made from the pass: dialog spacing, queue shows cards below 1024 px (the table clipped its action column at 768), no "All" tile when there is one status.
- Not browser-verified: Fail result and its note, Reassign and Cancel round dialogs, Fail verification and Verify dialogs, evidence linking in the Timeline and the result dialog, Close and Reopen dialogs, duplicate picker in the new dialog, keyboard-only pass, reduced motion in practice, bulk retest request across more than one engagement (the warning path).

## Phase 5B results (2026-11-13): retests, queues, SLA sweeps (backend)

- Retest rounds (`RetestRound`, `RetestItem`, migration 0007; ref `RS-E-2026-0001-R1`): a pentester with `retests.create` picks an assessor and findings in `pending_verification` (one open round per finding). **Only the assigned assessor can record results** (not the requester, not Super Admin); the requester or `retests.manage` (Super Admin) can reassign or cancel. Passed closes the finding, failed reopens it, both through the state machine in one transaction with the item update; a round completes when nothing is pending. Moving a finding by hand settles its item as `not_tested`. Endpoints: `GET/POST /retest-rounds`, `GET /retest-rounds/{id}`, `POST .../assign`, `.../cancel`, `.../items/{item}/result`. Rounds show only items whose findings the caller may see; a round with none visible is a 404.
- Permissions (rbac migration 0002 grants them on existing databases): `retests.view` (Pentester, Remediation, Super Admin), `retests.create` and `retests.record` (Pentester, Super Admin), `retests.manage` (Super Admin).
- Queues: `GET /queues/remediation` (needs `remediation.update_status`; open, in progress, reopened; overdue first, then due date, then severity; counts per status and overdue) and `GET /queues/verification` (needs `findings.verify`; longest waiting first; shows the open retest round). Both start from `scope_findings`, so they never show more than the findings list.
- Hourly beat tasks: `findings.sla_sweep` records each finding's first SLA breach once (audit event `finding.sla_breached` by "system", timeline entry, `sla_breached_at`; cleared if the deadline moves to the future) and `findings.expire_risk_acceptance` reopens expired risk acceptances through the state machine (system actor). Both are idempotent, one transaction per finding, skip archived engagements.
- Checks: 482 backend tests pass (54 new in `tests/test_retests.py` plus matrix rows), `make lint` clean, `make smoke` 34/34, `make drill` passed, real stack rebuilt (grants and tasks verified).
- Not in 5B: any screen (5C); notifications (none exist; the badges and queues in 5C are the signal).

## Phase 5A results (2026-11-13): state machine and remediation timeline (backend)

- State machine: `apps/findings/lifecycle.py` holds the one table of moves (blueprint section 5.4, plus the decisions below); `services.transition` is the only executor. One transaction per move: row lock, version check (409), permission check (403, audited), required note or input (400), status change, note, timeline entry and audit event commit together. `POST /findings/{id}/transition` takes `{to, version, note?, risk_accepted_until?, duplicate_of?}`. `publish`, `false-positive` and `duplicate` endpoints stay and call the machine.
- New data (migrations 0005, 0006): `RemediationActivity` timeline (append-only by database trigger; `GET/POST /findings/{id}/activity`, POST takes `fix_deployed`, `mitigated`, `comment` with optional evidence ids), finding fields `due_date`, `resolved_at`, `verified_at`, `verified_by`, `closed_at`, `risk_accepted_until`, `risk_acceptance_reason`, note kinds `verification` and `retest` (written only by transitions, never by hand).
- SLA: `due_date` set at publish from `SLA_DAYS` (env: critical 7, high 30, medium 90, low 180; info none); a severity edit recomputes it from the publish date; reopening keeps the original due date. `is_overdue` is computed (open, in progress, reopened and past due). Risk acceptance expiry must be in the future and within `RISK_ACCEPT_MAX_DAYS` (365).
- Decisions (user approved): findings stay editable in draft, open, in progress and reopened; Remediation users now see PoC and technical details (they must reproduce a finding to fix it; changed from hidden in 4A; technical notes stay team-only). False positive and duplicate can be reopened with `findings.reopen` and a written reason (default chosen by me); only Super Admin holds `findings.risk_accept`.
- Finding responses now carry `due_date`, `is_overdue`, `resolved_at`, `verified_at`, `verified_by`, `closed_at`, `risk_*` and `allowed_transitions` (moves the caller may make, advisory).
- Checks: 428 backend tests pass (44 new in `tests/test_lifecycle.py`), `make lint` clean, `make smoke` 34/34, `make drill` passed on the rebuilt stack.
- Not in 5A: retest rounds, beat tasks, queues (5B); all remediation screens (5C).

## Phase 4C results (2026-11-13): findings frontend

- Routes: `/findings` (cross-engagement list), `/findings/new?engagement=`, `/findings/:id` (Details, Notes, Evidence, History tabs), `/findings/:id/edit`, `/templates`. The engagement page Findings tab now shows the same list locked to that engagement. Nav gains Findings and Templates; on phones the bottom bar shows Overview, Tests, Findings and a More sheet (Organisations, Templates, Users, Roles, Account, Sign out).
- List: search, status, engagement, severity checkboxes, assigned to me, sort, paging (25), table on desktop and cards on phones, bulk select with Publish, Assign and Delete and a per-item result dialog (finding names, reason per skipped item).
- Detail: two-pane (content left, metadata right), publish, edit, false positive (reason), duplicate of (picker), delete, possible-duplicate and duplicate-of banners, notes with kind chooser (technical or remediation by permission), evidence gallery (image thumbnails, drag and drop upload with progress, 25 MB client check, server refusal text, own-file delete), history with change lines.
- Editor: template picker (create only), title, CWE search combobox, asset (in-scope assets only), CVSS 3.1 and 4.0 builder with paste field and live server-calculated score, severity select only when no vector, markdown write and preview for description, recommendation, technical details and PoC, reference list, assignment (members, only with `findings.assign`), version conflict panel ("Discard my edits and load the latest").
- Templates page: list, search, create, edit and delete (with `templates.manage`), same CVSS and CWE controls.
- Severity palette: colour plus a distinct icon shape plus the word (critical octagon, high triangle, medium diamond, low circle, info i), tokens in `tokens.css` for light and dark.
- Markdown renders with react-markdown, raw HTML skipped and images disallowed, links open with `noopener noreferrer nofollow`. Dependency added: `react-markdown`.
- Browser-verified on a throwaway `rs_qa` stack (removed with its own volumes): list, filters, bulk publish (1 ok, 3 reported), engagement tab, detail, script and image removed from rendered markdown, create from template, CVSS 4.0 live score (9.3 then 8.6 after Attack vector Local), CWE search and pick, publish, notes, image evidence upload and thumbnail, HTML evidence refused, history, edit and 409 conflict recovery, templates page, phone width (390) with no horizontal overflow on list, detail and tabs, editor, edit, templates and engagement findings tab, More sheet. Remediation user: sees only the assigned published finding, no actions, no technical or PoC section, draft returns 404, only remediation notes, can upload evidence.
- Checks: `tsc --noEmit` clean, production build ok, `make smoke` 34/34 on the rebuilt real stack. Backend untouched in 4C (384 tests from 4B still apply; not re-run).
- Not verified in a browser: dark theme on the new screens, tablet width, false-positive and duplicate dialogs, bulk assign and delete, template create, edit and delete, evidence delete, notes paging, history paging, keyboard-only use of the CWE combobox and tabs, Pentester role (only Super Admin and Remediation were used). The editor has no evidence drop zone (evidence is added on the finding page after the draft exists). No frontend unit tests yet.

## Phase 4B results (2026-11-13): notes, evidence, templates, markdown

- Notes: `FindingNote` (kind technical or remediation, append-only: no edit or delete route and a database trigger rejects UPDATE and DELETE). Technical notes need `finding_notes.technical` and are visible to that team only; remediation notes need `finding_notes.remediation`, are visible to everyone who sees the finding, and need a published finding. `GET/POST /findings/{id}/notes`. Audit stores the note id and length, never the text; technical note events are hidden from users without `finding_notes.technical`.
- Evidence: `Attachment` kind `evidence` tied to a finding (DB check constraint), same upload validation as documents, max 50 per finding. `GET/POST /findings/{id}/evidence`, `DELETE /findings/{id}/evidence/{attachment_id}` (own files with `evidence.delete_own`, any with `findings.delete`), download through `/attachments/{id}/download` (nginx X-Accel, audited). Visibility follows the finding plus `evidence.view`. Evidence is excluded from `/attachments`, document lists and the engagement timeline for users without `findings.view_draft`; it shows in the finding history.
- Templates: `FindingTemplate` library (`/finding-templates`, `templates.view` read, `templates.manage` write, optimistic version, unique name). `POST /findings` accepts `template`; template text fills what the caller omits, caller fields win, a caller-supplied severity or vector replaces the template's; source is recorded as `template`.
- Markdown: `apps/core/markdown.py` `render_markdown` (Python-Markdown then nh3 allow-list: no raw HTML, images, scripts, event handlers or non-http(s) links). Stored text is never changed. Nothing calls it yet: the PDF report (Phase 9) and any server-side preview will. The 4C UI renders with react-markdown without raw HTML.
- Dependencies added: `nh3`, `markdown`. Migrations: files 0002, findings 0003 and 0004 (trigger).
- Tests: 384 pass (57 new: evidence upload, validation, visibility, deletion rules, limits, archived, constraint; notes; templates; markdown attack set; RBAC rows and route coverage). Ruff clean, `make smoke` 34/34, `make drill` passed.
- Limits: evidence thumbnails are the full image (no resizing); soft-deleted evidence blobs are purged by the existing daily task after 30 days; no template categories or archiving (hard delete with audit); `render_markdown` is unused until Phase 9.

## Phase 4A results (2026-11-13): findings backend core

- App `findings`: `Finding` (ref `RS-F-NNNNNN`, soft delete, optimistic `version`), `CWE` (196 curated entries, seeded), `FindingCounter`. Dependency added: `cvss`. Migrations 0001 and 0002 applied to the real stack. Rules in ADR-0013.
- Endpoints: `/findings` (list with search, filters, severity-aware ordering; create), `/findings/{id}` (get, patch, delete = soft delete), `publish`, `false-positive`, `duplicate`, `history`, `POST /findings/bulk`, `POST /findings/cvss`, `/cwes`.
- Server-side CVSS 3.1 and 4.0 scoring, field-level write permissions, scoped visibility (drafts, assigned-only remediation), engagement-tagged audit, dedupe hash and possible-duplicate hints, full-text search (GIN).
- Tests: 327 pass (83 new: CVSS, create validation, field permissions, locking, lifecycle subset, visibility and two-engagement isolation, search, filters, ordering, bulk partial results, history redaction, engagement-history leak guard, RBAC matrix rows and route coverage). Ruff clean, `make smoke` 34/34, `make drill` passed.
- Decisions to confirm: remediation users do not see PoC or technical details; false-positive and duplicate are one-way until Phase 5; no restore for soft-deleted findings.
- Not in 4A: notes, evidence, templates, markdown sanitising (4B); all findings UI (4C); remediation state machine and SLA (Phase 5). No browser check (backend only).

## Phase 3C results (2026-11-13): frontend pages

- Routes: `/organisations`, `/organisations/:id` (Assets, Contacts, Engagements tabs), `/engagements`, `/engagements/:id` (Overview, Scope and assets, Findings placeholder, Team, Notes and documents, History). Nav items appear only when the role holds the view permission (hints only; the backend enforces).
- Organisations: list with search and archived filter, create and edit, archive and unarchive, logo upload and removal, asset create, edit and archive, contact create, edit and remove.
- Engagements: list with search, status, type, organisation, archived and overdue filters plus paging; create; edit with version check (a 409 shows a reload prompt); status buttons driven by the allowed transitions; archive and unarchive; scope asset link, in or out of scope toggle, unlink; team add and remove; notes with visibility; documents with drag and drop, progress bar, client-side 25 MB check, server refusal text (for example HTML), download and delete; paged history.
- Shared additions: `Tabs`, `Pager`, `Textarea`, `NotFoundOrError`, XHR `upload` helper, mobile bottom nav short labels ("Tests", "Orgs").
- Verified in the browser on a throwaway `rs_qa` stack (removed with its own volumes): Super Admin flows above at 1440, 768 and 390 widths in light and dark, no horizontal overflow on any new tab, real upload through nginx, HTML upload refused with the server message, oversize refused client-side, logo shown, conflict (409) path, and a Pentester who is a member of one engagement (sees only that engagement and organisation, no create, edit, archive, member or delete controls; unknown or out-of-scope id shows "not found or no access").
- Checks: `tsc --noEmit` clean, production build ok, `make smoke` 34/34 on the rebuilt real stack, `make lint` clean (needed `docker compose --profile test build backend-test` because the test image was stale). Backend untouched in 3C, so pytest and the drill were not re-run.
- Not verified in a browser: member role override and finding-scope options, asset edit and archive dialogs, contact edit and remove, notes visibility "everyone" read by a non-team user, history paging, keyboard-only walkthrough of tabs. Engagement `lead` cannot be set after creation (no edit field) and lead is not auto-added to the team. No frontend unit tests yet.

## Phase 3A results (2026-11-13): backend core

- Apps `organisations` (Organisation, Contact, Asset) and `engagements` (Engagement, EngagementAsset, EngagementMembership, EngagementNote, per-year ref counter). Migrations applied to the real stack; backup drill passed with the new tables and trigger.
- Endpoints: `/organisations` (+ `/assets`, `/contacts`, `archive`, `unarchive`), `/contacts`, `/assets` (+ archive), `/engagements` (+ `/status`, `/archive`, `/unarchive`, `/members`, `/members/{user_id}`, `/assets`, `/assets/{id}`, `/notes`, `/history`). Rules in ADR-0012.
- Asset types: blueprint list plus wireless, iot, active_directory, thick_client. Engagement type list also has `wireless`.
- Tests: 200 pass (67 new: CRUD, two-organisation isolation, membership and escalation, optimistic lock 409, status machine, archive read-only, scope assets incl. DB trigger, note visibility, history scoping, audit chain, role matrix and route coverage). Ruff clean. `make smoke` 34/34. `make drill` passed.
- Limits: a real concurrent ref-collision race is not tested (only the row lock is asserted), see ADR-0012. `ruff format` also reformatted a few existing backend files (whitespace only).
- Not in 3A: attachments, storage, logos (3B); frontend pages (3C); organisation and engagement counts in list responses (omitted so counts cannot leak out-of-scope data).

## Phase 3B results (2026-11-13): attachments and storage

- App `files` (Attachment: documents of an engagement, logos of an organisation; DB check ties each kind to its owner), `core.storage` (local volume, random keys), `files/validation.py`, `files.purge_deleted` beat task. Pillow added to `requirements.txt`.
- Endpoints: `GET/POST /engagements/{id}/documents`, `GET /attachments` (+ `?engagement=`), `GET /attachments/{id}`, `GET /attachments/{id}/download`, `DELETE /attachments/{id}`, `POST/DELETE /organisations/{id}/logo`. Organisations and engagements answer `DELETE` with 405 (never hard-deleted).
- nginx: read-only media mount, `internal` `/protected/` location, body limit 26 MB. Rules in `docs/SECURITY.md`.
- Tests: 244 pass (44 new: allowed and rejected types, polyglots, EXIF, zip bomb, zip slip, entry flood, oversize 413, path-traversal names, storage key safety, blob cleanup on DB failure, per-role upload, list and download scoping, download headers, delete and purge, archived read-only, audit, logos). Ruff clean, `make smoke` 34/34.
- Verified end to end on a throwaway stack through real nginx: upload, X-Accel download (body, filename, nosniff, CSP, no-store), direct `/protected/` is 404, 27 MB gets nginx 413, 25 MB plus 10 bytes gets JSON 413, HTML as .txt gets 400.
- `scripts/backup-drill.sh` now seeds a real organisation, engagement and attachment (plain SQL plus a blob) and verifies the row, the blob checksum and the engagement-asset trigger after restore. Drill passed. No new special grants needed in `db/sql/post-restore.sql`.
- Notes: a coarse permission gate answers 403 to anyone whose role lacks a document code (even for objects they cannot see), so no existence leak. Denials from that gate are not audited, as for platform permissions today. No per-engagement storage quota yet.

## Phase 2 results

- Backend: `accounts` (User, MFA, sessions), `rbac` (catalogue of 67 permissions, roles, resolver, guards), `audit` (hash chain, append-only). Endpoints: `/auth/*`, `/users`, `/roles`, `/permissions`.
- Frontend (design-taste-frontend applied, ADR-0009): sign-in, forced password change, TOTP enrolment and verification, app shell (sidebar, rail, bottom tabs), Users, Roles with permission grid, Account, dark theme, custom wordmark.
- Tests: 133 pytest tests pass (auth, MFA, escalation, RBAC matrix and route guards, audit integrity, bootstrap), ruff clean, `scripts/smoke.sh` 35/35, `scripts/backup-drill.sh` passed (including audit chain and privilege checks after restore).
- Browser-verified on a throwaway stack (removed): sign-in, password change, MFA enrolment, recovery codes, Users and Roles pages.
- Found and fixed during the drill: restore re-widened the runtime role's privileges on the audit table (now re-applied by `db/sql/post-restore.sql`).

## Phase 2 leftovers: UI verification (2026-11-13)

Done on a throwaway `rs_qa` stack (removed with its own volumes only; real `redshadow_*` volumes untouched).
- Browser-verified: create user and one-time password panel, user detail sheet, deactivate confirm and result, role create/save/delete, dark theme (Account), phone width (Users, Roles editor, no horizontal overflow), tablet rail with monogram, skip link, rail labels, dialog focus, reduced-motion rule present.
- Bugs fixed: modal dialogs rendered in the top-left (Tailwind preflight reset `margin`; added `margin: auto` to `dialog.modal`); on phones the Users desktop table and mobile cards both showed (component class `.table` collided with Tailwind's `.table` utility and overrode `hidden`; renamed to `.data-table`); tight spacing above the "Role" heading in the user sheet (`m-0` on the `<dl>` cancelled `space-y-8`).
- Not verified in a browser: Account password-change success, voluntary MFA enrolment from Account, reactivate and reset-password dialogs, role editor read-only states (Super Admin, own role), dark theme on every screen, keyboard-only walkthrough beyond dialog focus. Modal initial focus lands on the Close button, not the first field.
- Checks after fixes: `make lint` clean, `tsc --noEmit` clean, 133 pytest pass, `make smoke` 34/34 on the rebuilt real stack. `make drill` not re-run (no infrastructure change).

## Phase 1 results

- Stack: nginx, backend (gunicorn), migrate (one-shot), worker, beat, db, redis, secrets-init (one-shot). All healthy.

## Known gaps and deviations from the blueprint

- Frontend uses react-router and TanStack Query only; plain controlled forms and native `<dialog>` replace react-hook-form, zod and Radix to avoid extra dependencies. Generated OpenAPI types are not set up yet.
- Engagement membership resolver hooks exist and are tested against a fake provider; the real model arrives in Phase 3.
- MFA enforcement is per role only. No self-service MFA disable (admin reset only).
- Login timing parity is best effort and not measured. Throttling is per IP.
- No frontend unit or Playwright tests yet; the UI was verified manually in the browser pane. Mobile and tablet layouts were only spot-checked.
- No scheduled audit verification and no audit UI (Phase 6).
- Secrets are generated by a compose `secrets-init` service into a named volume, not by `scripts/init-secrets.sh` (the project requires one-command startup). Files are mode 0444 on an internal-only volume.
- Images use version tags, not digests (Phase 12). `db` and `redis` keep default capabilities.
- Self-signed certificate: browsers warn; LAN clients must trust it or use `TLS_MODE=provided`.

## Post-phase-12 branding and About (2026-11-13)

- Section 1 done: eclipse wordmark in the sidebar, mobile header and sign-in layout; favicon and app icons are the eclipse "O" (`logo-src/build_brand.py` regenerates them, `logo-paths.ts` and the report wordmarks).
- Section 2 done: `GET /api/v1/about` (any fully signed-in user; version, build, build date, Python and Django versions from `APP_VERSION`, `BUILD_ID`, `BUILD_DATE`; `make up` stamps build id and date). Frontend `/about` page (linked from Account and the footer) and a subtle "Built by Shadowconn" footer on every internal page, with a link to https://github.com/TheShadowConn. Tests: `backend/tests/test_about.py`.
- Section 3 done: system role **External Vendor** (`external_vendor`, 23 grants, `finding_scope` `own`, `dashboards.vendor`). New finding scope `own`: findings the user reported or is assigned; own import jobs only (`own_scope_restriction`); import duplicate checks use the uploader's scope so other vendors' findings are not revealed. Vendors may publish and import their own findings; they cannot verify, close, reopen, assign, delete, bulk update, generate reports or see team notes and audit. A vendor on two engagements sees their own findings on both. Role editor and team dialog offer "Own findings only"; vendor dashboard added. Seeding adopts a pre-existing custom role with the same name and resets it to the vendor defaults. Tests: `backend/tests/test_vendor.py`; suite 779 tests; `docs/RBAC_PERMISSION_MATRIX.md` regenerated; smoke now expects 4 system roles.
- Known shared surface: vendors on the same engagement can see engagement documents and shared notes (documents.view, engagement_notes.view_shared).
- Section 4 done: `docs/manual/RedShadow-User-Manual.pdf` (70 pages, A4, Racing Red theme). Source in `docs/manual` (`content/*.md`, `manual.css`, `build_manual.py`, 29 screenshots of a fictional Acme Corp engagement). Build with `make manual` (WeasyPrint in the backend test image, no network). The role tables, permission matrix and finding status moves are generated from `apps/rbac/catalogue.py` and `apps/findings/lifecycle.py`. Tests: `backend/tests/test_manual.py`. Chapters: roles, getting started, concepts, worked example, Super Admin, Pentester, Remediation Owner, External Vendor, verification and retests, audit, reports, administration, troubleshooting, appendices A to E.
- Rebuild the manual after UI or role changes. Screenshots are retaken with `docs/manual/capture/`: `seed_demo.py` builds a fictional Acme Corp in a scratch database (run from `backend/` with the test settings) and `capture.js` signs in as each role through the real login form and saves the 1280x800 shots (see the header of each file for the commands). Retaken for 1.4.0: dashboards, engagement pages and dialogs, scenario pictures and viewer, the import check step and list, a finding imported with gaps, and the vendor dashboard.

## Engagement cost (2026-11-15)

- `EngagementCost` (migration `engagements/0005_engagement_costs`): many lines per engagement, each with amount (> 0, 2 decimals), currency (44 ISO 4217 codes, `CURRENCIES` in `engagements/models.py`), category (labour, tools, travel, subcontractor, other), description, date, creator. Currencies are never converted; totals are per currency.
- API: `GET/POST /engagements/{id}/costs`, `PATCH/DELETE /engagements/{id}/costs/{cost_id}`. Audited: `engagement.cost_added`, `cost_updated`, `cost_deleted`. Archived engagements are read-only.
- Permissions (platform scope): `engagement_costs.view`, `engagement_costs.manage`. Super Admin only by default; Pentester, Remediation and External Vendor have none. Custom roles can be granted them. `docs/RBAC_PERMISSION_MATRIX.md` regenerated.
- Admin dashboard: `costs` block (totals per currency, top engagement/currency rows), `null` unless the user holds `engagement_costs.view`. Frontend: "Cost" tab on the engagement page (`features/engagements/CostTab.tsx`) and an "Engagement cost" panel on the admin dashboard.
- Tests: `backend/tests/test_costs.py` (10). Cost lines are not in PDF reports.

## Report theme and import asset column (2026-11-15)

- Report PDFs use the Racing Red theme of the app and manual: accent gradient cover with the white eclipse wordmark (`reports/assets/wordmark-white.svg`) and a ghost eclipse "O", red section rules, accent-tinted table rows. Gradient and heading tones derive from the template accent (`render._shade`). Default accent is `#ef233c` (migration `reports/0002_racing_red_accent` moves templates still on `#e5383b`; custom accents are kept).
- Assets carry a name and an identifier (IP, URL or hostname). The import "Asset" column matches either, case-insensitive, trailing slash tolerated (`imports/validation.asset_key`). The template CSV has three example rows (name, IP, URL); more header aliases map to Asset. Tests: `TestAssetColumn`, `test_template_download`.

## Eclipse loading animation (2026-11-15)

- `frontend/src/design/Loader.tsx`: `EclipseO` and `Loader`. The logo's O is a stroked rounded rectangle; a crimson arc circles it while the eclipse cut breathes (CSS in `design/components.css`). `prefers-reduced-motion` freezes it.
- Used for the pre-mount boot screen (`frontend/index.html`), the sign-in check splash, route suspense, `LoadingRows` and the busy state of every `Button`.

## Manual (2026-11-15)

- `docs/manual` updated: engagement cost (Super Admin chapter, dashboard panel), import Asset column (name, IP address or URL), report cover and accent, loading animation, troubleshooting entry, glossary, CSV appendix. PDF rebuilt (69 pages).

## Release 1.1.0 (2026-11-16)

- Version default raised to 1.1.0 (`APP_VERSION` in compose, Makefile and settings, shown on the About page and the manual cover). The manual PDF is rebuilt for 1.1.0.
- Contents of 1.1.0 since 1.0.0: engagement cost (per currency, Super Admin only by default), the Racing Red report theme, asset matching by name, IP or URL on CSV import, the eclipse loading animation, and the updated user manual.

## Release 1.4.0 (2026-11-25)

- **Test scenarios** (ADR-0023): an engagement lists use cases with their own name, description, pictures, planned dates and status (planned, in progress, tested, deferred, cancelled). No owner and no link from findings. Add, add several, edit, reschedule, defer, cancel, reorder, per-scenario history, progress bars, calendar bars, hourly reminders, scenarios copied by Clone, an interim-report section in the PDF, and a completion guard that asks for confirmation.
- **Role dashboards:** every role opens its own dashboard. Remediation no longer redirects to the queue and gets an "Open my queue" button. A scenarios panel lists late and soon-starting scenarios.
- **Import notice:** a chip and a short pop-up say whether you are importing assets or findings.
- **About:** an "About" entry in the menu.
- New permissions `engagement_scenarios.view` and `engagement_scenarios.manage` (rbac migration 0004); migrations `engagements/0007` and `files/0003`.
- User manual rebuilt for 1.4.0, with a new Test scenarios chapter.
- Workflow additions: a starter scenario library (OWASP Top 10, API Top 10, Mobile Top 10, internal network, cloud), a notification when a deferred scenario's date arrives, a "Retest this scenario" shortcut into the Verification queue, and a "Scenarios this week" panel on the Pentester dashboard.
- **Scenario pictures** are shown large (responsive grid) and open in a wide viewer with keyboard arrows.
- **Markdown in engagements:** In scope, Out of scope, Objectives, Methodology and Rules of engagement take markdown (bullets, numbers, links, bold, code) through an editor with a toolbar and live preview. Raw HTML and images are dropped and only http(s) and mailto links are kept, both in the browser and in PDF reports. No data migration: stored text is unchanged, and older plain text keeps its line breaks.
- **Scenario starts testing:** starting a scenario moves its engagement to In progress (audited, with a notification). Completed and cancelled engagements refuse with a clear message.
- **Dashboard:** uniform stat cards that line up at every width, "Engagements running" names the engagement, and a "Running now" panel lists each running engagement with its running scenarios. Page margins are tighter.
- **Follow-up polish:** the New and Edit engagement and scenario dialogs are wider (860 px) and the Markdown editors grow with their text instead of scrolling inside the dialog. Scenario descriptions take Markdown too. Scenario pictures show at their own proportions, with no letterbox bars.
- **Import findings, gaps allowed:** a new import mode, **Import everything, and fix the gaps later**, creates drafts for rows with a missing or unusable title, severity, CVSS vector, asset, CWE, date or reference. Each draft records its gaps (new `import_issues` field, migration `findings/0009`; `imports/0004` adds the mode), shows them on the finding page, clears a gap when its field is edited, and cannot be published until the gaps are fixed or marked reviewed (`POST /findings/{id}/import-reviewed`, audited). Two downloads sit beside the template: a CVSS guide (score ranges to severity) and the CWE list.
- **One dashboard per role:** Super Admin sees only the Administration dashboard (no tabs); each built-in role sees only its own. A custom role granted several dashboards still gets a tab for each.
- **Manual screenshots retaken** for the 1.4 screens (dashboard, engagement, scenarios, imports, finding gaps, vendor dashboard) with new figures for Markdown sections, scenario pictures and imports with gaps; the capture tools are in `docs/manual/capture/`.
- **Fixes after field testing (2026-11-26):** saving a reference with no label crashed the whole page (the API's nested error was drawn as text). References now take an optional label that defaults to the link, errors of any shape display safely, and an error boundary keeps one broken page from blanking the app. Drafts with import gaps show a **Needs review** badge and filter in the Findings list (`needs_review` field and `?needs_review=true`). Super Admin can delete finished imports from the history, one by one or with **Clear history** (`imports.delete_history`, `POST /imports/clear-history`); findings and assets are kept and only lose the link to the import. New **Costs** page (`GET /costs`, needs `engagement_costs.view`) opened from the dashboard cost card: all cost lines with filters, per-currency totals, a monthly timeline and a per-engagement breakdown.
- **Import delete fix:** deleting an import whose findings had already been deleted failed with "Internal server error" (a deleted finding is only hidden and still pointed at the import). Deleting an import, or clearing the history, now also clears that link on hidden findings.
- **Safety and awareness additions (2026-11-26):** (1) **Undo after delete:** deleting a finding (or several) shows an Undo bar for about 12 seconds, backed by `POST /findings/restore` (needs `findings.delete`, audited as `finding.restored`); the delete dialogs name the finding. (2) **Duplicate warning while typing** on the New finding form (`GET /findings/similar`: same title, same asset and endpoint, or shared title words; only findings the caller can see; never blocks saving). (3) **Backup status on the About page** for Super Admins: `scripts/backup.sh` calls `manage.py record_backup` (audit event `system.backup_completed`), the About API returns a `backup` block (`BACKUP_WARN_DAYS`, default 7).
- **Imports table:** fewer, better-sized columns with sensible wrapping and scrolling on narrow screens.

## Asset tags: filter and management (2026-11-26)

- Assets page: **Any tag** filter (the tab counts follow it), **Tag selected** (add and remove on ticked assets), **Manage tags** (rename, merge, delete).
- API: `GET /assets/tags`, `POST /assets/tags/assign|rename|delete`, `?tag=` on `GET /assets` and `/assets/summary` (`docs/API.md`). No migration: tags stay on `Asset.tags` (`apps/organisations/tags.py`).
- Verified: backend 1085 passed, 1 skipped; ruff, `tsc`, build clean; end-to-end sweep of write routes on a throwaway stack (257 requests, no unexpected failures); tag screens and main pages checked in the browser.
- Fixed: cloning, deleting or restoring an engagement, or naming yourself lead, no longer signs the acting user out. Other affected users are still signed out (`_bump_sessions` in `engagements/services.py`).


## Release 1.5.0 (2026-11-27)

Asset tags as departments (picker, column, filter bar, engagement scope, import template), Departments page, `tag` filters on findings and reports, Nessus/Burp/Nmap import (ADR-0024). New dependency `defusedxml`. No migration. Manual updated. Not done: verification against real scanner exports.

## Release 1.5.1 (2026-11-27)

Asset CSV export. Fixed: non-object import body 500; IP address read as hostname in scans; email could not leave the internal network (new opt-in `docker-compose.email.yml`); backup drill outdated and could write to the real media volume when run for another project; Add member and Remove offered your own account; Publish did not say which fields were missing. Checked: MFA and recovery codes, notification email to a local sink, backup drill on a test stack, destructive buttons and main forms. Not checked: real scanner exports, Safari and Firefox, a real mail server.

## Release 1.5.2 (2026-11-27)

Backup and restore in the app. Buttons not pressed before were pressed on a test stack. Fixed: Add or Enter on an identifier in Edit asset reloaded the page; saving a report style after a logo change was refused; deleting an asset asked for it again; `restore.sh` did not stop the report and maintenance services. Paused by the user: real scanner exports, Safari, Firefox, a real mail server.
