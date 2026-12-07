# CLAUDE.md — Rajamehar Online ISP Management Platform

Every session/agent MUST read this file first and update §8 (Progress log) and §7 (Roadmap
checklist) at the end of its work. Keep entries short and factual.

## 1. Source of truth
- Spec: `docs/PRD.md` (Bengali; plain-text copy of the Claude Doc
  https://claude.ai/artifact/BhWmMC4wY6U9Gsxm5qTo6K). Code samples / folder trees in the doc were
  lost in conversion — read the doc itself if you need them.
- If PRD and this file disagree, PRD wins, except the "Decisions" in §5 (agreed deviations).
- DB schema final form: PRD §10. Code rules: PRD §11. UI rules: PRD §12. Roadmap: PRD §9.1.

## 2. Stack & layout
- `backend/` Django 5.1 + DRF, JWT (simplejwt), drf-spectacular, Celery + Redis, PostgreSQL.
  Modular monolith; apps in `backend/apps/`: accounts, customers, plans, connections, network,
  billing, payments, crm, monitoring, notifications, core, accounting.
- `backend/integrations/` — ALL external calls (MikroTik, FreeRADIUS, bKash, later OLT/SMS) live
  here as adapters. Apps never import vendor libraries directly.
- `backend/common/` — base models, MAC normaliser, crypto, permissions, secrets store, DB router.
- `frontend/` React (Vite) + TypeScript strict + Tailwind + TanStack Query + React Router.
  See §10 for the built pages/components and what is still missing.
- `mobile/` React Native — not started (Phase 2), README only.
- `docker-compose.yml` (db, redis, api, worker, beat), `.env.example`, `.github/workflows/ci.yml`.
- Git: work on branch `claude/prd-projector-setup-uy7ugt` (it is currently also the repo's
  default branch, so a PR to itself is impossible — push directly).

## 3. Commands (run from `backend/`)
```
pip install -r requirements-dev.txt
pytest -q                      # uses config.settings.test (SQLite in-memory, fake provisioner)
ruff check . && black --check .
DJANGO_SETTINGS_MODULE=config.settings.test python manage.py makemigrations --check --dry-run
DJANGO_SETTINGS_MODULE=config.settings.test python manage.py spectacular --file /dev/null  # 0 errors
```
`DJANGO_SECRET_KEY` must be set (any value for tests). Frontend: `npm install && npm run lint && npm run build`.
Definition of done for every change: tests green, ruff+black clean, no missing migrations,
OpenAPI 0 errors, commit + push.

## 4. Mandatory conventions (from PRD §10/§11 + what is already built)
- Layers: views thin → `services.py` (writes/business logic) → `selectors.py` (reads).
  Celery tasks in `tasks.py` call services only.
- Tables `<app>_<entity>`; internal BIGINT id + `public_id` UUID exposed in APIs
  (`lookup_field = "public_id"`). Use `common.models` mixins: `TimeStampedModel`,
  `PublicIdModel`, `SoftDeleteModel`, `AppendOnlyModel`.
- Money: `DecimalField(max_digits=12, decimal_places=2)`, never float. BDT.
- Financial rows are immutable: `InvoiceLine`, `LedgerEntry`, `StatusHistory`, `AuditLog` are
  `AppendOnlyModel` (save-on-existing/delete raise). Corrections = new adjustment entries.
  Balance is always computed from `billing_ledger_entry` (`billing.selectors.current_balance`).
- FK on financial/audit tables: `PROTECT`. Soft delete (customers, plans, devices): `deleted_at`.
- MAC: always via `common.mac.normalize_mac` (`aa:bb:cc:dd:ee:ff`); one active MAC per connection
  across the system (partial unique constraint).
- Secrets: never in code/logs/DB plain. PPPoE password → Fernet-encrypted `Connection.password_ref`
  (TextField; ciphertext > 100 chars). Device/bKash creds → `common.secrets_store.get_credential(key)`
  reading env `VAULT_<KEY>` JSON (placeholder for a real vault).
- RBAC: `common.permissions.HasRole` + view attribute `allowed_roles` (may be a property that
  depends on `request.method`, see `network/views.py`); deny by default; superuser passes.
  Staff API: admin-only, no delete (deactivate), admins can't see/edit superusers, can't
  deactivate themselves or drop their own admin role; passwords only via `set_password` action
  and Django password validators.
- Audit: call `apps.core.services.audit(user, action, entity, entity_id, detail)` on every staff
  write; never put secrets in `detail`. For a ModelViewSet, mix in `common.audit_mixin.AuditedMixin`
  and set `entity = "..."` — it audits create/update/destroy automatically; if you override
  `perform_destroy` (e.g. for soft delete) call `self.audit_delete(instance)` yourself.
- Devices: `mgmt_ip` is `inet` on Postgres — never filter it with a non-IP string.
  Device delete is soft and refused while connections use it as `nas`. Roles seeded by migrations `accounts/0002_seed_roles` (admin, billing, support, noc) and
  `0003_seed_technician_role` (technician — field staff, only `/crm/work-orders/`, own jobs only).
- API: `/api/v1/`, pagination on, write endpoints for money require `Idempotency-Key` header
  (stored as `"<user_pk>:<key>"`). Throttle scopes: `payment` 10/min, `bkash_callback` 60/min.
- Device/gateway calls: timeouts, retries with backoff+jitter, never block the request thread.
- Uploads: only through `common.uploads` (`validate_upload` sniffs magic bytes: JPEG/PNG/WEBP/
  PDF, `UPLOAD_MAX_MB`; random stored name; `private_file_response` for downloads). MEDIA_ROOT is
  private: never add a `/media/` URL or web-server alias. Exclude `file` from admin forms.

## 5. Decisions / deviations already made (do not undo without asking the user)
1. DB = PostgreSQL (per PRD). The user's generic preferences mention MySQL; PRD wins here.
2. `Connection.nas` FK → `network.Device` added (not in PRD table) — needed to know which MikroTik
   terminates the PPPoE session.
3. MAC stored as normalised `CharField(17)` (not Postgres `macaddr`) so tests run on SQLite.
4. Connection status changes ONLY via actions (`activate`/`suspend`/`disconnect`, `reason`
   required); no DELETE on connections. Allowed transitions in `connections/views.py`.
5. Provisioning is desired-state reconciliation: `connections.provisioning.sync_connection` reads
   current DB state and pushes it (pending/disconnected → remove; active → enabled; suspended →
   disabled + session kick). Idempotent and order-independent.
6. Auto-restore only for connections whose last history reason is `auto:overdue`; manual
   suspensions are never auto-restored. Partial payment keeps the connection suspended.
7. bKash callback is untrusted: payment settles only when Execute/Query returns `Completed` AND
   amount + merchantInvoiceNumber match. A gateway-confirmed payment settles even if we had already
   marked it failed (`settle_payment(gateway_verified=True)`), so money is never lost.
8. Generic 24h pending-expiry job excludes bKash; bKash is resolved by `verify_pending_bkash`.

## 6. How key flows work (read before touching)
- Invoices: `billing.services.generate_invoice(conn, month)` — idempotent per (connection, month),
  price from `plans.selectors.price_on` (price on the cycle start), VAT, ledger debit. Cycle =
  `billing.cycles.cycle_starting(conn.billing_day, month)` (`Invoice.period_start/end`); setting
  `BILLING_CYCLE` calendar (day 1) | activation (billing_day = activation day, >28 → 1, set on first
  activation). Beat runs `generate_due_invoices(today)` DAILY 01:00 (idempotent, catches up missed
  days, never bills a part cycle a connection was activated inside).
- Payments: `payments.services.record_payment` (cash/bank) → `settle_payment` → allocate oldest
  open invoices → ledger credit → `connections.services.restore_paid`.
- bKash: `payments.bkash.start_checkout` → bKash page → `BkashCallbackView` → `handle_callback`
  (Execute) → `_apply_result` → `settle_payment`. Timeout → `unknown` → `verify_pending_bkash`
  (every 5 min) → `resolve` (Query). Abandoned >24h → failed. Client: `integrations/bkash/client.py`.
- Device sync: `change_status` → `enqueue_sync` (on_commit) → `sync_connection_task` (retries ×6)
  → adapters from `settings.NETWORK_PROVISIONERS` (`mikrotik`, `radius`, `fake`).
  `integrations/resilience.py`: per-device lock + circuit breaker (5 fails → open 120 s).
  Every attempt → `core.AuditLog`. `resync_failed_connections` every 10 min is the safety net.
- Beat schedule lives in `config/settings/base.py` (`CELERY_BEAT_SCHEDULE`).

## 7. Roadmap checklist (PRD §9.1) — tick when done, add new items as discovered
Phase 0
- [x] Repo layout, Docker compose, CI, .env.example, pre-commit
Phase 1 – MVP
- [x] Models: customers, zones, resellers, plans + price history, connections, MACs, status history
- [x] Billing: invoices, lines, append-only ledger, monthly invoice Celery job
- [x] Payments: cash/bank API with idempotency, allocation, auto-restore
- [x] REST API + RBAC: customers, plans (+prices), connections (+actions, MACs, resync), invoices
- [x] MikroTik (PPP secret) + FreeRADIUS (SQL + Disconnect-Request) provisioning, auto-suspend
- [x] bKash Tokenized Checkout (create/execute/query, reconciliation job)
- [x] Network device + credential-ref REST API (`/api/v1/network/devices|credentials/`)
- [x] Staff user management API (`/api/v1/accounts/staff|roles|me/`) + JWT login test
- [x] Basic CRM tickets + leads (crm_ticket, crm_ticket_event, SLA policy, crm_lead) — PRD §4.3, §10.5
- [x] Billing adjustments (discount/late fee/credit note with approval) — PRD §10.4
- [x] Audit log for all staff writes (customers, plans, connections, payments/bKash,
  devices, credentials, staff, device sync) via `common.audit_mixin.AuditedMixin`
- [x] Web UI started: login, dashboard, customers (list/detail/form), connections
  (list/detail+actions, new/create form), invoices (list+detail), payments (list+detail),
  tickets (list/detail+create form), leads (list/detail+create form, convert action), plans
  (list/detail+create form, price history), network devices+credentials (admin), staff/role
  management (admin) — see §10
- [x] Django admin registrations for all models
- [x] DB-level append-only protection (trigger/permissions) for ledger — currently app-level only
- [x] docker-compose: FreeRADIUS DB + schema; `suspended` group (Auth-Type Reject) + plan groups
- [ ] Verify on real hardware/sandbox: MikroTik staging router, FreeRADIUS, bKash sandbox
Phase 2
- [x] MAC-mismatch flagging (RADIUS accounting → `monitoring.RadiusSession`, PRD §5.2) — see §8
- [x] Device health check + alerts (TCP probe every 30 s, down after 2 failures, ack) — see §8
- [x] Alert email to admin/noc staff (`notifications.Message` log + `integrations/notify/`) — see §8;
  SMS/push still missing (no SMS provider chosen)
- [x] OLT/ONU polling skeleton: SNMP v2c adapter + capability probe, ONU table, PON counts,
  signal log, low-signal alerts, ONU↔connection binding — see §8. **OIDs unverified** (no real OLT)
- [x] PON mass-outage detection → `monitoring.Incident` + affected connections + auto master
  ticket + emailed `pon_outage` alert (PRD §5.2 P1) — see §8
- [x] SNMP v3 (authNoPriv/authPriv) for OLT polling + real-UDP tests against an in-process agent
- [ ] Verify V-SOL OIDs on a real V1600D4-L/D8 per firmware; CLI (SSH/Telnet) adapter fallback
- [x] Downtime / SLA report (`/api/v1/monitoring/reports/downtime/`, `/reports/downtime`) — see §8
- [x] Live per-connection online status (RADIUS session + ONU fallback) on connection list/detail
- [x] Per-connection status history + single-customer offline time in the SLA report
- [ ] customer app, staff app, SMS (provider not chosen yet).
- [x] Customer self-pay bKash via per-invoice pay link (`/pay/:token`) — see §8
Phase 3: CRM pipeline, field service, resellers, auto outage tickets, accounting/reports.
- [x] Field service work orders (survey/install/repair, technician role, schedule) — see §8
- [x] Accounting: expenses (void, never edit), daily cash closing, mini P&L + cash flow, dues aging
- [x] Client timeline + call log + follow-up reminders (PRD §4.3 P1)
- [x] Monthly usage + daily traffic graph + top users from RADIUS accounting (PRD §5.2 P0)
- [x] Invoice + money-receipt PDF (print pages, browser Save-as-PDF) — see §8
- [x] Customer CSV import/export (PRD §4.1) — see §8
- [x] Terminated connection status + plan upgrade/downgrade with pro-rata (PRD §4.1) — see §8
- [x] Customer documents + geo-location, ticket attachments (private uploads) — see §8
- [x] Ticket context panel (connection, live status, NAS/ONU/alerts/outage, dues) — PRD §4.3 P0
- [x] Billing cycle by activation date + daily invoice job (PRD §4.2 P0) — see §6/§8
- [x] Multi-branch / zone / POP management (PRD §4.1 P1) — see §8
- [x] Customer email notices: invoice, payment, due reminder, suspension (PRD §4.2 P0; SMS waits for a provider) — see §8
- [ ] Resellers + commission (**PRD §15 open question — ask the user how commission works**)
Phase 4: replicas/partitioning, Juniper/NETCONF, anomaly detection.

## 8. Progress log (newest last; one entry per work session)
- Phase 0 scaffold (commit e162c23).
- Phase 1 core models + billing/payment services (cd44afe).
- REST API + RBAC + Celery billing jobs (0d8f81f, OpenAPI fix after).
- Connection API + role seed (2c8bb3f).
- MikroTik/RADIUS provisioning + auto suspend/restore (71a46a3).
- bKash Tokenized Checkout (9d0a337). Tests: 40 passing.
- Network device/credential API + staff/role/me API + `core.services.audit` (see git log).
  Tests: 50 passing.
- CRM tickets + leads: `/api/v1/crm/tickets|leads|categories|sla-policies/`. Ticket status/
  assignment change only via actions (`comment`, `assign`, `status`); every change is an
  append-only `TicketEvent`. SLA `sla_due_at` computed from `SlaPolicy(category, priority)` at
  creation if a policy exists, else null. Closed tickets (resolved/closed) reject further status
  changes (409). Lead `convert` action sets `converted_customer` + status. Work orders, incidents
  and the client timeline (PRD §10.5 crm_work_order, monitoring_incident) are NOT built — P1/P2.
  Tests: 57 passing.
- Audit extended to customers, plans (+add_price), connections (+activate/suspend/disconnect/
  add_mac/update), payments (+bkash_initiate/bkash_callback) via `common.audit_mixin.AuditedMixin`
  (`perform_create`/`perform_update`/`perform_destroy`/`audit_delete` helper for soft-delete
  overrides). `AuditLog.detail` now uses `DjangoJSONEncoder` so UUID/Decimal/date values in
  `detail` don't crash — pass model instances or raw values freely, don't pre-stringify.
  Tests: 58 passing.
- Next suggested: web UI (login, customers, connections, invoices, payments) per PRD §11–§12.
- Found and fixed a critical gap while building the connection create form: `ConnectionSerializer`
  was missing `nas`, `pppoe_password`, `sync_status`, `sync_error`, `synced_at` — a scripted edit
  in the earlier MikroTik/RADIUS session silently hadn't applied (see §9 pitfall on `black`
  reformatting breaking scripted replacements). This meant the API could never set a NAS on a
  connection or a custom PPPoE password, defeating device provisioning via the API. Rewrote the
  serializer in full, added regression test `test_api_exposes_nas_password_and_sync_fields`.
  Tests: 60 passing.
- Built connection create form (`/connections/new`): `CustomerPicker` (reusable search-as-you-type,
  `components/ui/`), `usePlans` hook, `ConnectionForm`/`ConnectionFormPage`, "নতুন সংযোগ" button on
  the connections list (gated to admin/billing/support/noc via `PermissionGate`). Verified
  end-to-end with Playwright against a live backend+frontend (screenshots sent to user, no console
  errors): customer search/select, plan dropdown, PPPoE username, save → navigates to detail page.
- Next suggested: invoice/payment detail pages, ticket create form, lead pages per §10.
- Built invoice + payment detail pages. Backend: `InvoiceSerializer` nests `lines` + `connection`;
  added `PaymentDetailView`/`PaymentDetailSerializer` (`GET /api/v1/payments/<public_id>/`,
  roles admin/billing/support) nesting `allocations` (invoice public_id + invoice_no + amount) and
  `received_by` username. Frontend: `pages/invoices/InvoiceDetailPage.tsx`+`useInvoice.ts`,
  `pages/payments/PaymentDetailPage.tsx`+`usePayment.ts`; list pages link invoice_no/paid_at to
  `/invoices/:id` and `/payments/:id`. New regression tests `test_invoice_detail_exposes_lines`,
  `test_payment_detail_shows_allocations`. Tests: 62 passing. Verified end-to-end with Playwright
  (login → invoice detail shows line items → payment detail shows allocated invoice → link back
  to invoice detail), no console errors.
- Next suggested: ticket create form, lead pages per §10.
- Built ticket create form + lead pages (list/create/detail with convert). Backend:
  `crm.selectors.leads_queryset` (search by name/phone, used by `LeadViewSet.get_queryset`);
  no other backend change needed (ticket create, lead create/convert endpoints already existed).
  Frontend: `pages/tickets/{TicketForm,TicketFormPage,useCreateTicket}`, new
  `hooks/useTicketCategories.ts`, new `Textarea` export in `components/ui/FormField.tsx`; new
  `pages/leads/{LeadsListPage,LeadForm,LeadFormPage,LeadDetailPage,useLead}`; added lead/ticket
  statuses to `StatusBadge`'s central `STATUS_MAP`; moved `Ticket`/`TicketEvent`/`TicketCategory`/
  `Lead` types out of `types/index.ts` into new `types/crm.ts` (index.ts was at the 150-line
  eslint limit); added "লিড" to the sidebar. New regression test
  `test_lead_list_searchable_by_name_or_phone`. Tests: 63 passing. Verified end-to-end with
  Playwright (ticket create → detail timeline; lead create → convert → status badge updates),
  no console errors.
- Next suggested: network device/credential pages (admin), staff/role management page, plan
  management page per §10.
- Built plan management, network device/credential, and staff/role pages. No backend changes
  needed (all three APIs already existed, full CRUD). Frontend: `pages/plans/` (list+create,
  detail with price-history table + "add price" `Dialog`), `pages/network/` (devices list+create+
  detail, credentials list + create `Dialog`, a credential picker on the device form split by
  `kind`), `pages/staff/` (list, create `Dialog`, edit `Dialog` with `RoleCheckboxes` for
  roles + an activate/deactivate toggle — reuses `common.permissions` roles shown via
  `GET /api/v1/accounts/roles/`). New types in `types/admin.ts` (Device, CredentialRef, Staff),
  extended `Plan` with `validity_days`/`prices`. Added sidebar entries (প্ল্যান, ডিভাইস,
  ক্রেডেনশিয়াল, স্টাফ), each role-gated. Verified end-to-end with Playwright: credential create →
  device create (picks the credential) → device detail; plan create → add price → price shows in
  history; staff create → role checkbox → edit dialog → role change persists (confirmed in DB).
  Pitfall hit during verification, not a code bug: `FormField` wraps its children in an outer
  `<label>`, so a Playwright selector like `label:has-text("support") input` also matches the
  outer field label and, since `page.click()` isn't strict-mode, silently clicks the first
  checkbox instead of erroring — select by exact label text or a scoped `label.flex` class
  instead. Tests: 63 passing (no backend change this round). No console errors.
- Next suggested: Django admin registrations for all models; Bengali i18n centralization; wider
  Toast usage in mutations — per §10/§7.
- Built Django admin for every model (§7 item done). New `common/admin.py` (`ReadOnlyAdminMixin`:
  no add/change/delete, for `AppendOnlyModel`-backed admins — the model's own `save`/`delete`
  already raise, but the mixin keeps the admin UI from offering a form that would 400). Registered:
  accounts (User via a `UserAdmin` subclass with `roles` in `filter_horizontal`, Role), customers
  (Customer — `nid_enc` excluded entirely, never shown even as ciphertext; Zone; Reseller), plans
  (Plan with a read-only `PlanPrice` inline), connections (Connection — `password_ref` excluded;
  `ConnectionMac` inline; read-only `StatusHistory` inline + its own admin), network (Device,
  CredentialRef), billing (Invoice with a read-only `InvoiceLine` inline, no delete; read-only
  LedgerEntry), payments (Payment/GatewayTxn — no add/delete, since both are created only through
  `record_payment`/the bKash flow; read-only `Allocation` inline), crm (Ticket with a read-only
  `TicketEvent` inline + no delete; Lead with `status`/`converted_customer` read-only; TicketCategory;
  SlaPolicy), core (read-only AuditLog). Verified with `manage.py check` (0 issues) and Playwright:
  logged into `/admin/`, confirmed all 19 model list pages return 200 with no console errors, and
  the index correctly shows "দেখুন" (view-only) vs "যোগ করুন"/"পরিবর্তন" per model's permissions.
  Tests: 63 passing (no app-code change this round, only `admin.py` files + `common/admin.py`).
- Next suggested: Bengali i18n centralization, wider Toast usage in mutations, mobile breakpoint
  audit — per §10.
- Wired `useToast` into the remaining untouched mutations: `TicketDetailPage` (status-change
  `<Select>` — success/error toast; comment-add already had an error toast from before, unchanged),
  `PlanDetailPage`'s add-price `Dialog`, `CredentialsListPage`'s create `Dialog`, `StaffListPage`'s
  create `Dialog` and its `EditStaffDialog` (both the role-save and activate/deactivate buttons —
  split `EditStaffDialog` into its own file `pages/staff/EditStaffDialog.tsx` since adding toast
  code pushed `StaffListPage.tsx` over ESLint's 150-line `max-lines` limit). No backend change.
  `ConnectionActionBar` already had Toast from an earlier session. Ruff/black/pytest (63 passing,
  unchanged) and frontend lint+build clean. Verified end-to-end with Playwright: add-price on a
  plan and create-staff each show the Bengali success toast and the data persists (screenshots).
  Toast coverage is now complete across all mutating dialogs/forms in the app.
- Next suggested: Bengali i18n centralization, Logo component + brand SVGs, mobile breakpoint
  audit — per §10 (Storybook is P2, lowest priority of what's left there).
- Built Logo component + brand SVG asset. `assets/brand/logo-mark.svg` (navy rounded-square mark,
  accent-orange "R" monogram — a simple original wordmark/icon made for this project, not any
  existing company's branding) + `components/ui/Logo.tsx` (`size: sm|md|lg`, `variant: mark|full`,
  renders the mark via `<img>` plus the "রাজমেহার অনলাইন" wordmark — no svgr plugin in `vite.config.ts`,
  so it's loaded as a URL asset, not inlined as a component). Replaces the plain-text brand div in
  `Sidebar` (size sm, white wordmark) and `LoginPage` (size lg, navy wordmark, centered). No backend
  change. Frontend lint+build clean. Verified with Playwright screenshots at both sizes (login page,
  dashboard sidebar) — renders correctly, no console errors besides the pre-existing favicon 404.
- Next suggested: Bengali i18n centralization, mobile breakpoint audit — per §10 (Storybook is P2).
- Mobile breakpoint audit (PRD §12.7), core layout pieces: `AppLayout`/`Sidebar`/`Topbar` — sidebar
  is now a slide-in drawer (overlay + backdrop) below `lg` (1024px), opened via a hamburger button
  in `Topbar`, closes on backdrop click/X/nav; static beside content at `lg`+ as before (icon-rail
  at `md` from the PRD table was skipped — simplification, not yet built). `Column<T>` gained
  `priority?: 1|2|3` (default 1); `DataTable` now renders rows as stacked cards (priority 1/2
  fields only) below `md`, and the real `<table>` at `md`+ with priority-3 columns hidden until
  `lg` — applied the PRD's own example priorities to `InvoicesListPage`'s columns, other pages
  still default every column to priority 1 (safe, no regression, but not yet tuned per page).
  `Dialog`/`ConfirmDialog`: bottom sheet (rounded top only, slides from bottom) below `sm`, centered
  modal at `sm`+, both scrollable to `max-h-[90vh]`. Dashboard's `StatCard` grid fixed to
  `grid-cols-1 sm:grid-cols-2 lg:grid-cols-4` (PRD table) instead of 2 cols at every width. Added
  `menu`/`filter` glyphs to `Icon`. NOT done this round (left for later, see §10 NOT-built):
  `FormField` two-column groups at `sm`+ (every form is still one column always — no regression,
  just not yet wider on desktop), `FilterBar` as a bottom-sheet filter button (current flex-wrap
  layout already reflows acceptably on narrow screens, so left as is), sticky save/cancel bar on
  mobile forms, `Tabs` horizontal scroll (not checked). No backend change. Frontend lint+build
  clean; backend 63 tests unchanged. Verified with Playwright at 360px (mobile) and 1440px
  (desktop): drawer open/close, plans list as cards vs. full table, dialog as bottom sheet vs.
  centered modal, dashboard stat grid — screenshots confirm each, no console errors.
- Next suggested: Bengali i18n centralization; the mobile items noted above as NOT done; Storybook
  (P2, lowest priority).
- More PRD §12.7 responsive items: `Tabs` now `overflow-x-auto` with `shrink-0` buttons (scrolls
  instead of wrapping on narrow screens). New `components/ui/FormGrid.tsx` (1 col mobile, 2 cols
  `sm`+, wrap a field in `sm:col-span-2` to span both) and `components/ui/FormActions.tsx` (sticky
  bottom bar below `sm`, plain row at `sm`+ — relies on the parent form keeping its `p-5` so the
  negative-margin bleed lines up). Applied both, as a reference implementation, to `CustomerForm`
  and `ConnectionForm` (removed their old `space-y-4`/manual save-row markup) — every other
  multi-field form on the site (plans, tickets, leads, devices, staff, add-price/add-credential
  dialogs) still uses the old one-column `space-y-3`/`space-y-4` layout and is NOT yet converted to
  `FormGrid`/`FormActions`. Explicitly skipped this round: `md`-width icon-rail sidebar (PRD's icon
  rail needs a per-nav-item icon set that doesn't exist yet — `Icon.tsx` only has ~8 generic
  glyphs — so Sidebar still goes straight from drawer to full-width static, no rail step) and
  `FilterBar` as a bottom-sheet-with-button (current `flex-wrap` layout already reflows acceptably
  on narrow screens, left as is rather than building a sheet for little gain). No backend change.
  Frontend lint+build clean; backend 63 tests unchanged. Verified with Playwright at 360px vs.
  1440px on `CustomerForm`: one column vs. two-column grid with the address field spanning full
  width, no console errors.
- Next suggested: Bengali i18n centralization; converting the remaining forms to
  `FormGrid`/`FormActions` (optional polish, not required — current one-column layout already
  works on every screen size); Storybook (P2, lowest priority); icon-rail sidebar (needs a nav
  icon set designed first).
- Converted the remaining standalone page forms to `FormGrid`/`FormActions`: `PlanForm`,
  `DeviceForm`, `LeadForm`, `TicketForm` (removed their `space-y-4` + manual save-row markup, same
  pattern as `CustomerForm`/`ConnectionForm`). Full-width fields (`CustomerPicker`, the ticket body
  `Textarea`) wrapped in `sm:col-span-2` or kept outside the grid, matching how `ConnectionForm`
  already handled its picker. Left as one column, by design: the small create `Dialog` forms
  (`PlanDetailPage` add-price, `CredentialsListPage` create, `StaffListPage` create/edit) — dialogs
  are `max-w-md`, too narrow for a second column to help. No backend change. Frontend lint+build
  clean; backend 63 tests unchanged. Verified with Playwright: all four forms render correctly at
  1440px (two columns) and `TicketForm` at 360px (one column, sticky action bar) — no console
  errors beyond the pre-existing favicon 404.
- Next suggested: Bengali i18n centralization; Storybook (P2); icon-rail sidebar (needs a nav icon
  set); `FilterBar` bottom sheet (low priority, current flex-wrap already works).
- Billing adjustments (PRD §10.4, roadmap §7 item ticked). New `billing.Adjustment` model
  (migration `0002_adjustment`): `customer`/`invoice` FK (PROTECT), `kind`
  (discount/credit_note/late_fee/waiver), `amount`, `reason`, `created_by`, nullable
  `approved_by`/`approved_at`. Not an `AppendOnlyModel` itself (only `approved_by`/`approved_at`
  are ever set, once, via the `approve` action) — the `LedgerEntry` it eventually posts is the
  append-only record. `billing.services.create_adjustment` just inserts the row (no balance
  effect yet); `approve_adjustment` (atomic, `select_for_update`) sets the approval fields and
  posts one `LedgerEntry` — credit for discount/credit_note/waiver, debit for late_fee — using the
  existing `post_ledger` helper, so `current_balance` picks it up immediately. `/api/v1/billing/
  adjustments/` (`AdjustmentViewSet`, list/retrieve/create + `approve` action, no update/delete):
  create needs role admin/billing, approve needs admin only; `approve` also 403s if the same user
  created it (maker-checker) and 409s if already approved. Audited (`create`, `approve`). Admin
  site: `AdjustmentAdmin`, add-disabled (created only via the API) and delete-disabled. New tests
  in `apps/core/tests/test_api.py` (`test_adjustment_requires_approval_before_posting_to_ledger`,
  `test_adjustment_late_fee_increases_balance`) — pitfall hit: the view's `approve` action first
  wrote `adjustment = approve_adjustment(adjustment, ...)` as a bare call, so the stale pre-approval
  object (the service re-fetches its own copy with `select_for_update` and mutates that, not the
  caller's) got serialized back with `approved_by: null`; fixed by assigning the service's return
  value. Frontend: new `types/billing.ts` (`Adjustment`, `AdjustmentKind`), `pages/invoices/
  useAdjustments.ts` (list by invoice + create + approve mutations), `pages/invoices/
  AdjustmentsSection.tsx` (list with per-row approve button gated to admin via `PermissionGate`,
  "নতুন সমন্বয়" `Dialog` form gated to admin/billing) — mounted at the bottom of
  `InvoiceDetailPage`. Tests: 65 passing. Ruff/black/migrations/OpenAPI all clean. Verified
  end-to-end with Playwright: propose a discount → pending toast + row shows no approve button for
  billing → admin approves → row shows "অনুমোদিত: admin (date)", no console errors beyond the
  pre-existing favicon 404.
- Next suggested: remaining §7 roadmap items — DB-level append-only protection (trigger/
  permissions) for the ledger, docker-compose FreeRADIUS DB+schema, verify on real hardware/
  sandboxes; or the frontend items above (Bengali i18n, icon-rail sidebar, Storybook).
- DB-level append-only protection for the ledger (§7 item ticked). New migration
  `billing/migrations/0003_ledger_db_trigger.py`: `RunPython(forwards, backwards)`, both guarded
  with `if schema_editor.connection.vendor != "postgresql": return` so it's a safe no-op on SQLite
  (confirmed table name via `manage.py sqlmigrate billing 0001` — Django's default naming gives
  `billing_ledgerentry`, no explicit `db_table` override anywhere). On Postgres it creates a
  `plpgsql` function `billing_ledgerentry_block_write()` that raises, with `BEFORE UPDATE`/
  `BEFORE DELETE` triggers on `billing_ledgerentry` calling it — enforcing at the DB level what
  `AppendOnlyModel` already enforces in Python. Not verified against a live Postgres instance in
  this sandboxed environment (no Postgres available here); syntax follows standard Postgres
  trigger-function conventions. Migration applies cleanly on SQLite (confirmed: `migrate billing`
  succeeds, trigger SQL skipped). Tests: 65 passing (unchanged). Ruff/black/makemigrations --check/
  spectacular all clean (0 OpenAPI errors — no API-visible change).
- Next suggested: docker-compose FreeRADIUS DB + schema (suspended group + plan groups); verify on
  real hardware/sandboxes (MikroTik, FreeRADIUS, bKash — needs real external services, may not be
  fully achievable in this sandboxed environment); or the frontend items (Bengali i18n, icon-rail
  sidebar, Storybook — all lower priority).
- docker-compose FreeRADIUS DB + schema (§7 item ticked). New `docker/radius-init/01-radius-db.sh`
  (mounted at `/docker-entrypoint-initdb.d/01-radius-db.sh` on the `db` service): on first init of
  the postgres data volume, creates the `radius` role/database (from `RADIUS_DB_USER/PASSWORD/
  NAME` in `.env`, matching `config/settings/base.py`'s existing `radius` DB alias) then loads
  `docker/radius-init/radius-schema/radius-schema.sql` into it — standard FreeRADIUS tables
  (radcheck, radreply, radgroupcheck, radgroupreply, radusergroup, radacct, radpostauth, nas)
  matching the columns `integrations/radius/provisioner.py` already reads/writes raw SQL against.
  Schema file lives in a subdirectory so postgres's docker-entrypoint-initdb.d scanner (top-level
  only) doesn't also auto-run it against the main `rajamehar` DB. Seeded `radgroupcheck` row
  `('suspended', 'Auth-Type', ':=', 'Reject')` — `RadiusProvisioner.apply` already assigns
  suspended connections to the `suspended` radusergroup (`SUSPENDED_GROUP` in provisioner.py), so
  this is the piece that actually makes FreeRADIUS reject their auth. Plan groups (one per active
  `Plan`, named `plan.name`, matching `build_state`'s `profile=plan.name`) are created on demand by
  that same per-connection `radusergroup` insert — no static seed possible since plans are managed
  in the app — but their group-level rate limit is kept in sync via a new idempotent management
  command `backend/apps/plans/management/commands/sync_radius_plan_groups.py` (upserts
  `radgroupreply` `Mikrotik-Rate-Limit` per active plan from `upload_kbps`/`download_kbps`; no-ops
  with a warning if `radius` isn't in `NETWORK_PROVISIONERS`); this is informational/defense-in-
  depth only — the live apply/remove path still writes the rate limit directly per-connection to
  `radreply`, unchanged. Not verified against a live Postgres/FreeRADIUS in this sandboxed
  environment (no docker/postgres available here) — docker-compose.yml validated as parseable
  YAML only; `sync_radius_plan_groups` verified to skip cleanly under test settings
  (`NETWORK_PROVISIONERS=fake`). Tests: 65 passing (unchanged, no model/API change).
  Ruff/black/makemigrations --check/spectacular all clean.
- Next suggested: verify on real hardware/sandboxes (MikroTik staging router, FreeRADIUS, bKash
  sandbox — needs real external services, likely not fully achievable in this sandboxed
  environment); or the frontend items (Bengali i18n centralization, icon-rail sidebar, Storybook —
  all lower priority, Storybook explicitly P2).
- Built the `md`-width icon-rail sidebar (§10 NOT-built item done — see §10 for the full
  breakdown: `Sidebar`/`Topbar` changes, new `Icon.tsx` glyphs, Playwright verification at 3
  widths). No backend change. Tests: 65 passing (unchanged).
- Next suggested: Bengali i18n centralization (frontend, lowest-effort remaining item — PRD §11.1
  says texts belong in an i18n file, currently inline Bengali in every component; revisit only if
  English is ever needed, otherwise optional polish); `FilterBar` bottom-sheet (low priority,
  current layout already works); Storybook (P2, lowest priority). Backend Phase 1 is otherwise
  complete except "verify on real hardware/sandbox" (needs real MikroTik/FreeRADIUS/bKash
  services this sandboxed environment doesn't have).
- Per-page `Column` priority tuning (§10 NOT-built item done — see §10 for the full list of pages
  tuned). No backend change. Tests: 65 passing (unchanged). Frontend lint+build clean. Verified
  with Playwright at 800px (tablet): `CustomersListPage` shows কোড/নাম/অবস্থা/ফোন (phone is
  priority 2, visible at md as expected), `PlansListPage` correctly hides বিলিং (priority 3) at
  tablet width — no console errors beyond the pre-existing favicon 404.
- Next suggested: Bengali i18n centralization (optional, revisit only if English is needed);
  `FilterBar` bottom-sheet (low priority); Storybook (P2, lowest priority). These three are now
  the only remaining items on the frontend NOT-built-yet list; backend Phase 1 is complete except
  "verify on real hardware/sandbox" (needs real external MikroTik/FreeRADIUS/bKash services).

- MAC-mismatch flagging (Phase 2, PRD §5.2 "MAC ম্যাচিং", user picked this over self-pay/OLT).
  New `integrations/radius/accounting.py` (`recent_sessions()`: raw SQL on the `radius` alias's
  `radacct` — open sessions + started/stopped in the last hour, newest 5000; returns
  `AccountingSession` dataclasses). Added standard `callingstationid`, `acctterminatecause`,
  `acctupdatetime` columns + start/open indexes to `docker/radius-init/.../radius-schema.sql`
  (init script only runs on a fresh volume — an existing radius DB needs those columns ALTERed in).
  New model `monitoring.RadiusSession` (PRD §10 `monitoring_radius_session`; migration
  `monitoring/0001_initial`; unique(acct_session_id, nas_ip), index(connection, -started_at),
  `mac_mismatch` bool). `monitoring.services.sync_radius_sessions(sessions)` upserts sessions for
  known `pppoe_username`s, normalises the Calling-Station-Id MAC, flags a session when the
  connection has ≥1 active registered MAC and the seen MAC isn't one of them, bumps
  `ConnectionMac.last_seen` on a match, and writes one `core.AuditLog` (`mac_mismatch`, entity
  connection) only the first time a session is flagged. Deliberately never auto-binds an unseen
  MAC (a clone would register itself) and never flags connections with no registered MAC.
  `monitoring.tasks.sync_radius_sessions_task` (beat every 5 min, no-op unless `radius` in
  `NETWORK_PROVISIONERS`). API `GET /api/v1/monitoring/sessions/?connection=&mac_mismatch=true`
  (list-only, roles admin/noc/support). Read-only admin. Frontend: `pages/monitoring/
  {sessionColumns,MacMismatchListPage}` (`/monitoring/mac-mismatches`, sidebar "MAC মিসম্যাচ",
  new `alert` icon), `pages/connections/SessionsSection` on the connection detail page (gated
  admin/noc/support since billing can open that page but not the sessions API), new `BytesText`
  in `format.tsx`, badge statuses `online/offline/mac_mismatch/mac_ok`. Tests: 70 passing (5 new in
  `apps/monitoring/tests/test_mac_mismatch.py`). Ruff/black/migrations/OpenAPI clean. Verified
  end-to-end with Playwright (seeded one matching + one mismatching session via the service):
  mismatch page lists only the flagged session, connection detail shows both with correct badges,
  no console errors beyond the favicon 404. `recent_sessions()` SQL itself is unverified against a
  live FreeRADIUS Postgres (none in this sandbox).
- Next suggested (Phase 2): device health/alerts (`monitoring_device_status_log`, `monitoring_alert`
  — needs a notification channel; SMS provider still not chosen), customer bKash self-pay, SNMP/OLT
  adapter skeleton (mock-tested only here). Optional: mark a mismatch as reviewed / bind the seen
  MAC from the UI (needs a product decision on who may bind).

- Device health check + alerts (Phase 2, PRD §5.2 P0 "ডিভাইস হেলথ চেক ... ২ মিনিটের মধ্যে অ্যালার্ট").
  New `integrations/health.py` `tcp_probe(host, port)` — TCP connect to the device's `api_port`
  (no root needed, unlike ICMP; SNMP polling belongs to the future OLT adapter). Probe is a setting
  (`DEVICE_HEALTH_PROBE`) so tests pass fakes. New models (migration `monitoring/0002`):
  `DeviceHealth` (one row per device: status unknown/up/down, consecutive_failures, latency,
  last_error, last_checked_at), `DeviceStatusLog` (`AppendOnlyModel`, PRD monitoring_device_status_log
  — **deviation: only status transitions are stored, not every 30 s check**, to keep the table
  small until Phase 4 partitioning), `Alert` (PRD monitoring_alert; kind `device_down`, severity,
  message, opened/resolved, ack_by/ack_at; partial unique = one open alert per device+kind).
  `monitoring.services.check_devices(probe=None)` probes all active devices in a
  `ThreadPoolExecutor` (≤32 workers, so 100+ devices with 2 s timeouts still fit in one interval;
  threads only probe, DB writes happen after in the main thread), then `_record_probe` per device
  (atomic, `select_for_update`): down only after `DEVICE_DOWN_AFTER_FAILURES` (default 2)
  consecutive failures — a single failure keeps the last status, no flapping — opens an alert +
  audit `alert_open`; back up resolves it + audit `alert_resolve`; `Device.last_seen` set on every
  successful probe; a probe that raises counts as a failure. `check_devices_task` beat every
  `DEVICE_HEALTH_INTERVAL_SECONDS` (default 30, `expires` = interval so a backlog is dropped, not
  replayed). Worst-case alert latency ≈ 2 intervals + timeout ≈ 62 s. API `/api/v1/monitoring/
  alerts/` (list/retrieve, `?open=true&device=`, roles admin/noc/support) + `acknowledge` action
  (admin/noc, 409 if already acked, audited); alerts are never created/resolved by staff.
  `DeviceSerializer` gained read-only `health_status`/`health_latency_ms`/`health_checked_at`
  (`DeviceViewSet` now `select_related("health")`). Read-only admins for all three models. Env
  vars added to `.env.example`. Frontend: `pages/monitoring/{AlertsListPage,useAlerts}`
  (`/monitoring/alerts`, খোলা/সব tabs, acknowledge button gated admin/noc, toast), sidebar "অ্যালার্ট"
  (bell icon), health column on `DevicesListPage`, health + last-check on `DeviceDetailPage`, badge
  statuses `up/down/unknown/warning`. Tests: 74 passing (4 new in `apps/monitoring/tests/
  test_device_health.py`, incl. a real `tcp_probe` against a local socket). Ruff/black/migrations
  clean, OpenAPI 0 errors. Verified end-to-end with the real TCP probe: device on 127.0.0.1:8000
  (live backend) → up, device on a closed port → one alert after the 2nd check; Playwright:
  alert listed, acknowledge → toast + "admin" in the column, devices list shows চালু/বন্ধ, no
  console errors beyond the favicon 404. NOT built: alert delivery (SMS/push/email — SMS provider
  not chosen), ONU/signal alerts (need the OLT adapter), outage incidents/auto-tickets (Phase 3).
- Next suggested: alert notifications once a channel is chosen (email via Django is possible now
  with SMTP settings, SMS needs a provider); customer bKash self-pay (needs a customer
  auth/link design); SNMP/OLT adapter skeleton (mock-tested only here).

- Alert email notifications (Phase 2, PRD §5.2 "অ্যালার্ট (SMS/পুশ/ইমেইল)" — email part). New
  `integrations/notify/` (`DeliveryError`, `get_sender(channel)` from `settings.NOTIFICATION_CHANNELS`
  = `{"email": "integrations.notify.email.EmailSender"}`; add an `"sms"` adapter there once a
  provider is chosen, no app change needed). `EmailSender` wraps Django `EmailMessage` (SMTP
  settings from env, `EMAIL_TIMEOUT=10`; vars added to `.env.example`), raises `DeliveryError`.
  New model `notifications.Message` (PRD §10 notifications_message + `recipient_user`, `subject`,
  `body`; migration `notifications/0001`; status queued/sent/failed, attempts, error, sent_at;
  index(status, created_at)). Templates are **in code** (`apps/notifications/templates.py`,
  Bengali, no emoji) — deviation from the PRD's DB `notifications_template`, move to DB when staff
  need to edit them. `notifications.services.notify_alert(alert, "opened"|"resolved")` queues one
  message per active admin/noc user with a non-empty email and sends via
  `send_message_task` on commit (retries ×5, backoff 30 s→15 min + jitter); `send_message` is
  idempotent (skips `sent`), counts attempts, stores the error on failure (failed rows after the last
  retry = dead letter, visible in the read-only `MessageAdmin`). Hooked into
  `monitoring.services._record_probe` on alert open/resolve (resolve now saves each open alert
  instead of a queryset `.update()` so it can notify per alert). No frontend change, no new API.
  Tests: 76 passing (2 new in `apps/notifications/tests/test_alert_email.py`: recipients
  filtered by role/email/active, open+resolve emails, failure logged then retry succeeds, no
  resend). Ruff/black/migrations/OpenAPI clean. Also sent a real email through a local SMTP sink
  (aiosmtpd) with the SMTP backend: delivered, Bengali subject correctly RFC 2047-encoded.
- Next suggested: SMS adapter once the user picks a provider (PRD §15: Bangladeshi bulk SMS,
  masking, Unicode, delivery reports); customer bKash self-pay (needs a customer auth/link
  design); SNMP/OLT adapter skeleton (mock-tested only here).

- Customer bKash self-pay link (Phase 2, user's choice). New `payments.PayLink` (migration
  `payments/0003_paylink`): invoice FK PROTECT, `token_hash` (sha256, unique — **the raw token is
  never stored**; it exists only in the URL returned once at creation), created_by, expires_at
  (`PAY_LINK_TTL_DAYS`, default 7), revoked_at, last_used_at. Service `apps/payments/paylinks.py`:
  `create_pay_link` (409 `not_payable` unless invoice issued/partial with amount due),
  `get_valid_link`, `revoke`, `start_link_checkout` — amount is always recomputed server-side
  (total − paid), never from the client; reuses an INITIATED txn for the same amount from the last
  10 min (idempotency prefix `paylink:<pk>:`) so double clicks don't open two checkouts; settlement
  is unchanged (verified bKash Execute/Query → `settle_payment`, allocation goes oldest-first across
  the customer's open invoices as for any payment). Staff API: `GET/POST /api/v1/payments/pay-links/
  [?invoice=]` (admin/billing/support; list never returns tokens), `POST .../<id>/revoke/`
  (admin/billing); both audited. Public API (no auth, throttle scope `pay_link` 30/min):
  `GET /api/v1/payments/public/pay/<token>/` (invoice no, customer name+code, month, total, amount
  due, status, expiry — no phone/address), `POST .../bkash/` → `{bkash_url}`; 404 bad token, 410
  expired/revoked, 409 nothing due, 502 bKash down. Settings `PUBLIC_APP_URL`, `PAY_LINK_TTL_DAYS`
  (+ `.env.example`). Frontend: public routes outside `RequireAuth` — `pages/pay/{PublicShell,
  PublicPayPage,PaymentResultPage,usePublicPay}` (`/pay/:token`, `/payment/result` = the existing
  `BKASH_RESULT_URL`; public calls use plain fetch, never the staff JWT); `pages/invoices/
  {PayLinksSection,usePayLinks}` on the invoice detail page (create shows the URL once + copy,
  list with state, revoke); badge statuses expired/revoked/cancel. Tests: 79 passing (3 new in
  `apps/payments/tests/test_paylinks.py`). Ruff/black/migrations/OpenAPI clean. Verified end-to-end
  with Playwright against a live backend whose bKash client was swapped for a fake (temporary
  settings, deleted after): staff creates link → customer page at 390px shows ৳500 due → pay →
  real callback view → result page "সফল" → link now shows paid, invoice paid, bogus token shows
  "লিংকটি সঠিক নয়", no console errors. Not built: sending the link by SMS (no provider yet) —
  staff copy it manually for now.
- Next suggested: SMS adapter (needs a provider; would also deliver pay links + alerts), SNMP/OLT
  adapter skeleton (mock-tested only here), frontend leftovers (i18n file, FilterBar sheet,
  Storybook).

- OLT/ONU polling (Phase 2, user's choice "OLT/SNMP skeleton"). Models (migrations
  `network/0002`, `monitoring/0003`+`0004`): `Device.polling_method` (snmp/cli/api, set by the probe),
  `network.OltPort` (device, port_no, pon/uplink, max_onu; unique(device, port_no)),
  `network.Onu` (PRD network_onu: serial unique, olt_port/onu_index nullable = not currently seen,
  unique(olt_port, onu_index); mac normalised; status unknown/online/offline; rx/tx dBm Decimal;
  connection FK nullable — **set only by staff**, never auto-matched), `monitoring.OnuSignalLog`
  (AppendOnly; **deviation**: one sample per ONU per `ONU_SIGNAL_LOG_MINUTES` (60) + every status
  change, not every poll), `Alert.onu` + kind `onu_low_signal` (constraints: one open alert per
  device+kind when onu is null, per onu+kind otherwise). Adapter `integrations/olt/`: `snmp.py`
  (`SnmpClient`, pysnmp 7 asyncio wrapped in `asyncio.run`, GET + bounded bulk walk, all failures →
  `OltError`, a `DeviceUnavailable`; community never in messages; new dep `pysnmp>=7.1,<8`),
  `profiles.py` (OID profiles; `vsol-epon` picked by sysObjectID prefix `1.3.6.1.4.1.37950` AND a
  successful test walk of its serial column; **its column OIDs are placeholders, not confirmed on
  a real V1600D — fix after an snmpwalk, or override with env `OLT_SNMP_PROFILES`**), `__init__.py`
  (`client_for` reads `{"community"}` from the device's credential ref via `get_credential`;
  `probe`, `read_onus`, `parse_power` — decimal string = dBm, bare int × `power_scale`, values
  outside −50..10 (e.g. −65535 "no reading") → null; hex OctetStrings decoded). Service
  `apps/monitoring/olt.py`: `poll_olt(device)` inside `device_session` (per-OLT lock + breaker);
  unsupported firmware → `polling_method=cli` + ONUs unknown; any failure → that OLT's ONUs
  `unknown` with last readings kept (PRD §5.3); success → `apply_readings`: upsert ports/ONUs by
  serial, frees a slot when another serial now occupies it (swap-safe), ONUs missing from a good
  read → unknown, low-signal alert below `ONU_LOW_RX_DBM` (−27) resolved only at ≥ threshold+1 dB
  (hysteresis), audited `alert_open/alert_resolve` entity onu; ONU alerts are **not emailed**
  (would flood staff; only device_down emails). Beat `poll_olts_task` every
  `OLT_POLL_INTERVAL_SECONDS` (300) fans out one `poll_olt_task` per active OLT (expires = interval).
  API: `/api/v1/network/onus/` (list/retrieve/PATCH `connection` only, `?device=&port=&status=
  &connection=&signal=low&search=` serial/mac/pppoe; roles admin/noc/support; audited) + `signal`
  action (last 200 samples); `/api/v1/network/olt-ports/?device=` (online/total per PON);
  `POST /network/devices/<id>/poll/` (admin/noc, 409 if not an OLT, audited); `?search=` added to
  `/connections/` (pppoe/customer name/code — used by the binding picker). Settings + `.env.example`:
  `OLT_POLL_INTERVAL_SECONDS`, `OLT_SNMP_PORT`, `ONU_LOW_RX_DBM`, `ONU_SIGNAL_LOG_MINUTES`.
  Frontend: `pages/network/onus/{OnusListPage,OnuDetailPage,onuColumns,useOnus}` (`/network/onus`
  with সব/অফলাইন/দুর্বল সিগন্যাল/অজানা tabs + `?device=`; detail with connection bind/unbind via new
  `components/ui/ConnectionPicker.tsx` and signal history), `pages/network/OltPortsSection.tsx` on
  OLT device detail (PON online/total, "এখনই পোল করুন"), `DbmText` in format.tsx, `signal` icon,
  sidebar "ONU", badges signal_ok/signal_low, ONU serial link on alerts. Tests: 86 passing (7 new in
  `apps/monitoring/tests/test_olt.py`, fake SNMP agent). Ruff/black/migrations/OpenAPI clean.
  Real `SnmpClient` checked only against a closed port (timeouts → `OltError` in ~0.7 s; pysnmp API
  calls valid) — starting an snmpsim agent was blocked in this sandbox, and no real OLT exists here.
  Verified end-to-end with Playwright (temporary settings with a fake SNMP client, deleted after):
  OLT detail → poll now → PON1 2/2, PON2 0/1 → ONU list low-signal tab shows the −28.60 dBm ONU →
  bind to connection `rahim` / unbind → signal history → alert listed with ONU serial; 390px card
  view; no console errors.
- Next suggested: run `snmpwalk` on one real V-SOL OLT per firmware and fix `profiles.py`; CLI
  adapter fallback; PON mass-outage incident (P1); SMS adapter (needs a provider).

- PON mass-outage incidents + auto master ticket (PRD §5.2 P1, §10 monitoring_incident /
  monitoring_incident_connection). Models (migrations `monitoring/0005`, `crm/0002`):
  `monitoring.Incident` (device, olt_port, started/ended, affected_count, + `baseline_online` not in
  PRD; one open per port), `monitoring.IncidentConnection` (unique(incident, connection)),
  `Alert.Kind.PON_OUTAGE`, `crm.Ticket.incident` FK (PRD ticket.incident_id) and
  **`Ticket.customer` now nullable** — only for system outage master tickets; staff-created
  tickets still require a customer via `TicketCreateSerializer`. Detection `apps/monitoring/
  outages.py`, called per port from `olt.apply_readings` (which now tracks per-port was-online/
  online-now/dropped): open when ≥ `OUTAGE_DROP_RATIO` (0.8) of ≥ `OUTAGE_MIN_ONUS` (4) ONUs that
  were online go offline in one poll (unknown/missing ONUs don't count; the first poll never
  triggers); records affected connections (bound ONUs that dropped); `crm.services.
  create_outage_ticket` (category "আউটেজ" auto-created, priority critical, SLA from policy, ticket_no
  `TKT-YYYYMM-OUT<incident>`); one critical `pon_outage` alert per device (emailed via
  `notify_alert`); audit `incident_open`. Ends when online ≥ 50% of baseline: `resolve_outage_ticket`
  (skips a ticket staff already closed), alert resolved only when no other port of that OLT is still
  out, audit `incident_end`. A failed OLT poll never opens an incident (ONUs go unknown, device health
  covers reachability). API `GET /api/v1/monitoring/incidents/[?open=true&device=]` (+ retrieve,
  nested affected connections, ticket id/no; roles admin/noc/support); ticket API gained `incident`.
  Read-only `IncidentAdmin`. **Also fixed a pre-existing bug**: `common/admin.py`
  `ReadOnlyAdminMixin.has_add_permission(request)` lacked the `obj` arg Django passes for inlines,
  so admin change pages of Invoice, Connection, Ticket (and the new Incident) returned 500 — the
  earlier admin verification only opened list pages; new regression test `apps/core/tests/
  test_admin.py` opens change pages (fails without the fix). Frontend: `pages/monitoring/
  {IncidentsListPage,IncidentDetailPage}` (`/monitoring/incidents`, চলমান/সব tabs; detail lists
  affected connections), sidebar "আউটেজ" (`zap` icon), master-ticket banner on `TicketDetailPage`
  linking to the incident, badges ongoing/ended, `Ticket.customer` typed nullable. Tests: 90 passing
  (3 new in `apps/monitoring/tests/test_outage.py` + the admin test). Ruff/black/migrations/OpenAPI
  clean. Verified end-to-end with Playwright (outage seeded through the real `apply_readings`:
  6 online → 5 offline): incidents list (5/6, ticket link) → detail with 3 affected connections →
  master ticket with banner + system note → alert listed → tickets list renders the customer-less
  ticket; no console errors.
- Next suggested: verify V-SOL OIDs on a real OLT (send snmpwalk output); downtime SLA report;
  SMS adapter (needs provider) to tell affected customers about outages; CLI adapter; SNMP v3.

- Downtime / SLA report (PRD §5.2 P1 "ডাউনটাইম নিয়ে SLA রিপোর্ট"). Read-only, no model change.
  `apps/monitoring/reports.py` `downtime_report(start, end)` (end inclusive, Asia/Dhaka day
  bounds, period capped at "now"): incidents overlapping the period, each clipped to it (ongoing
  ones count until now); per port: incidents, affected ONUs, downtime minutes, availability %
  (1 − downtime/period; exact because a port has at most one open incident); per connection (from
  `IncidentConnection`): incidents, downtime, availability, worst 50 first; summary: incidents,
  ongoing, outage minutes, affected connections, connection-downtime minutes; ticket SLA for
  tickets opened in the period: met (closed ≤ sla_due_at), breached (closed late or still open
  past due), pending, no_sla, met_pct over met+breached. Only PON outages count as downtime —
  single-customer faults aren't measured there (no per-connection online history yet) and appear
  in the ticket SLA part instead. API `GET /api/v1/monitoring/reports/downtime/?start=&end=`
  (default this month so far; 400 if end < start or > 366 days; roles admin/noc/support; typed
  response serializers for OpenAPI). Frontend `pages/reports/{DowntimeReportPage,
  useDowntimeReport}` (`/reports/downtime`, sidebar "SLA রিপোর্ট" with new `chart` icon): date
  range, 4 StatCards, per-port and per-connection tables, client-side CSV download (UTF-8 BOM for
  Excel). Tests: 92 passing (2 new in `apps/monitoring/tests/test_downtime_report.py`: clipping at
  both period ends, ongoing incident, exact availability, ticket SLA buckets, API defaults/
  validation/RBAC). Ruff/black/migrations/OpenAPI clean. Verified end-to-end with Playwright:
  2 outages (90 + 40 min) → cards "২ ঘ ১০ মি", PON1 98.723% (matches the elapsed month), CSV
  downloaded with Bengali names, an empty November range shows the empty state, 390px layout;
  no console errors.
- Next suggested: per-connection online history (RADIUS sessions/ONU status) so single-customer
  downtime can be measured too; verify V-SOL OIDs on a real OLT; SMS adapter (needs provider).

- SNMP v3 for OLT polling + real SNMP-over-UDP tests (PRD §7 "SNMP v2c/v3"). `integrations/olt/
  snmp.py`: `validate_credential(cred)` — v2c `{"community"}` or v3 `{"version": "3", "user",
  "auth_protocol", "auth_key", "priv_protocol", "priv_key"}` (auth md5/sha/sha224/sha256/sha384/
  sha512, priv des/aes/aes192/aes256, keys ≥ 8 chars, priv requires auth, authNoPriv allowed);
  errors name the field only, never a secret; `SnmpClient(host, credential, port)` now takes the
  validated dict (was a bare community) and builds `CommunityData` or `UsmUserData`; `__repr__`
  hides secrets. `integrations.olt.client_for` passes the vault JSON through `validate_credential`.
  **Bug found and fixed by the new real-agent test**: pysnmp renders OID values/names MIB-resolved
  (`SNMPv2-SMI::enterprises.37950.1.1`), so the probe's sysObjectID prefix match would have failed
  on every real OLT (all marked unsupported) — the fake-client tests couldn't see it. Now
  `_text()`/`_oid()` always produce numeric dotted OIDs. New `integrations/tests/snmp_agent.py`:
  an in-process pysnmp responder (own thread + event loop on a pre-bound 127.0.0.1 UDP socket,
  custom MIB controller serving a static OID table, v2c community + v3 SHA-256/AES user) — usable
  by any future SNMP test. New `integrations/tests/test_snmp_client.py` (6 tests): GET/walk/full
  probe + ONU read over v2c and v3, absent object → None, walk stops at the column boundary, raw
  OctetString MAC decoded, wrong community / wrong v3 key → `OltError` without the secret,
  credential validation rules, `poll_device` end-to-end with a v3 credential from the vault env.
  Tests: 98 passing. Ruff/black/migrations/OpenAPI clean. No UI change (secrets live in the vault;
  `.env.example` documents both JSON shapes). V-SOL column OIDs are still placeholders.
- Next suggested: real OLT snmpwalk to fix `profiles.py` (the probe/transport path is now
  verified); per-connection online history; SMS adapter (needs provider); CLI adapter.

- Live online status per connection (no hardware needed; groundwork for per-connection downtime).
  `RadiusSession.last_update_at` (migration `monitoring/0006`) filled from radacct `acctupdatetime`
  (`AccountingSession.updated_at`). `monitoring.selectors.with_online_status(qs)` annotates a
  Connection queryset in SQL (no N+1): `pppoe_status` from the newest session (stopped → offline;
  open and last stop/update/start within `RADIUS_SESSION_STALE_MINUTES` (15) → online; older or
  none → unknown — a NAS that stops sending interim updates never shows a stale "online");
  `onu_status` from bound ONUs ("" if none); `online_status` = PPPoE if known, else ONU, else
  unknown; `last_online_at`. `ConnectionViewSet` uses it + `?online=online|offline|unknown`;
  serializer exposes all four read-only. Frontend: সব/অনলাইন/অফলাইন/অজানা tabs + "লাইভ" badge column
  on `ConnectionsListPage`, "লাইভ" badge + "PPPoE: … · ONU: …" + "শেষ দেখা" on
  `ConnectionDetailPage`. Tests: 100 passing (2 new in `apps/monitoring/tests/test_online_status.py`).
  Ruff/black/migrations/OpenAPI clean. Verified with Playwright (seeded open/stopped sessions + an
  offline bound ONU): tabs filter correctly, detail shows offline + last seen, 390px cards; no
  console errors.
- Next suggested: per-connection downtime history (status transitions log) for single-customer
  SLA; V-SOL OIDs on a real OLT; SMS adapter (needs provider).

- Per-connection status history + single-customer downtime. New `monitoring.ConnectionStatusLog`
  (AppendOnly, migration `monitoring/0007`; connection PROTECT, status online/offline/unknown,
  changed_at; transitions only). `apps/monitoring/live.py` `record_connection_status()` snapshots
  `with_online_status` for **active** connections and bulk-inserts only changes (going offline uses
  the session stop time, bounded to stay ordered; first-ever `unknown` is not logged); connections
  that leave `active` get one closing `unknown` row — suspension/disconnection is never counted as
  downtime. Beat `record_connection_status_task` at minute 2-59/5 (2 min after the RADIUS sync).
  Report: `downtime_report` gained `offline` (per connection: offline minutes clipped to the
  period, availability, `drops` = offline transitions inside the period; state at period start
  taken from the last earlier transition; `unknown` time not counted) + summary
  `offline_connections`/`offline_minutes`. API `GET /api/v1/monitoring/status-history/
  ?connection=` (admin/noc/support). Read-only admin. Frontend: `pages/reports/
  OfflineConnectionsTable` on the SLA report, `pages/connections/StatusHistorySection` on connection
  detail (duration of each state), new `DateTimeText` in format.tsx; types `OfflineRow`,
  `StatusLogEntry`. Tests: 102 passing (2 new in `apps/monitoring/tests/test_status_history.py`).
  Ruff/black/migrations/OpenAPI clean. Verified with Playwright (history seeded + real recorder run):
  detail shows 4 transitions with durations, report shows karim 2 h 21 m / 98.008% / 2 drops; no
  console errors. CSV download still only covers the PON-outage connection table.
- Next suggested: V-SOL OIDs on a real OLT (needs snmpwalk); SMS adapter (needs provider); CLI
  adapter; mobile apps (Phase 2); frontend leftovers (i18n file, FilterBar sheet, Storybook).

- Field service work orders (PRD §4.3 P1 + the P0 lead "সার্ভে/অনবোর্ডিং ওয়ার্ক অর্ডার" step,
  §10.5 crm_work_order). New role `technician` (migration `accounts/0003`, constant
  `common.permissions.TECHNICIAN`). Model `crm.WorkOrder` (migration `crm/0003`): wo_no
  `WO-YYYYMM-<pk>`, kind survey/install/repair (**survey added** for the lead step), status
  pending→scheduled→in_progress→done | cancelled, ticket/lead/customer/connection/onu FKs (PROTECT),
  technician, scheduled_at, address (defaults to the customer's), description, result,
  cancel_reason, created_by, started/completed_at. Service `apps/crm/work_orders.py` (row-locked
  transitions; `WorkOrderError` → 409): create needs a ticket, lead or customer (ticket fills
  customer/connection, closed ticket refused, connection must belong to the customer); `assign`
  only to an active technician; `complete` — repair on a ticket adds a timeline comment (ticket
  stays open for support to confirm), survey on a new lead → lead `surveyed`, an ONU serial binds
  that ONU to the WO's connection **only if the ONU is unbound** (never moves another customer's
  ONU). API `/api/v1/crm/work-orders/` (`apps/crm/work_order_views.py`; list/retrieve/create +
  `assign`/`start`/`complete`/`cancel`, `technicians/`; filters `open,status=a,b,technician=me,
  date,ticket,lead,customer,kind`): office roles admin/support/noc do everything; a technician-only
  user sees only their own WOs (others 404) and can only start/complete; every action audited
  (`entity=work_order`). The serializer carries customer name/code/phone, address, PPPoE username,
  so technicians never need the customer APIs. Read-only admin. Frontend: `pages/work-orders/
  {WorkOrdersListPage (চলমান/আজ/সম্পন্ন/বাতিল/সব), WorkOrderDetailPage, WorkOrderActions,
  CreateWorkOrderDialog, WorkOrdersSection, workOrderColumns, useWorkOrders}`; section +
  create button on ticket detail (repair) and lead detail (survey); sidebar "ওয়ার্ক অর্ডার" (`tool`
  icon); dashboard/customers/connections/tickets links now gated to office roles (they 403 for a
  technician) and `/` redirects a technician-only user to `/work-orders` (`useIsFieldOnly`); on WO
  detail a technician sees customer/ticket as text, not links; `Role` type gained `technician`;
  badges scheduled/done/cancelled. Tests: 104 passing (2 new in `apps/crm/tests/
  test_work_orders.py`; role-count assertions updated for the 5th role). Ruff/black/migrations/
  OpenAPI clean (0 errors, no new warnings). Verified with Playwright: support creates a WO from a
  ticket → assigns tech1 with a time → tech1 logs in, lands on their list (only nav item), at
  390px starts + completes with an ONU serial → ONU bound to the connection (DB), result comment
  on the ticket, WO shown done on the ticket; 4 audit rows; no console errors.
- Next suggested: resellers + commission (PRD §4.2/§10), accounting (expenses, daily cash
  closing, mini P&L), client timeline; still blocked: V-SOL OIDs (snmpwalk), SMS (provider),
  CLI adapter (sample output), mobile apps (field app would reuse `/crm/work-orders/`).

- Accounting (PRD §4.2 P1 "খরচ, লেজার, দৈনিক ক্যাশ ক্লোজিং, রিপোর্ট (আয়, বকেয়া, মিনি-P&L)").
  New app `apps/accounting` (PRD §10 has no tables for it; names follow §11): `ExpenseCategory`
  (7 Bengali defaults seeded by `0002_seed_categories`; deactivate, never delete), `Expense`
  (public_id, category PROTECT, amount, spent_on, paid_via cash/bank/bkash, vendor, note,
  created_by, idempotency_key, voided_at/by/void_reason — **never edited/deleted; a mistake is
  voided once with a reason, voided rows drop out of every total**), `CashClosing` (AppendOnly,
  unique(cashier, business_date); snapshot of cash_received/cash_expenses/expected/counted/
  difference/payments_count). `services.py`: `create_expense` (Idempotency-Key required,
  `"<user_pk>:<key>"`; future date / non-positive amount refused), `void_expense` (refused if it is
  a cash expense on a day the cashier already closed), `cash_summary` (successful cash payments
  `received_by` the cashier that Asia/Dhaka day − their non-voided cash expenses), `close_cash`
  (no future day; once per cashier+day → 409). `reports.py`: `pnl_report(start,end)` accrual —
  invoices by service month (issued/partial/paid) minus VAT + approved late fees − approved
  discount/credit_note/waiver (by approval date) − expenses by category; plus cash flow
  (payments by paid_at per method − expenses); `dues_report()` open invoices aged by due date
  (not due/1–30/31–60/61–90/90+) + top 50 customers. API `/api/v1/accounting/`: `expense-categories`
  (read admin/billing, write admin), `expenses` (list/retrieve/create + `void` admin-only; filters
  `start,end,category,voided=true`), `cash-closings` (list — billing sees own, admin all; create;
  `today/?date=&cashier=` preview; only an admin may act for another cashier), `reports/pnl/`,
  `reports/dues/` (admin/billing). All writes audited. Read-only admin for expenses/closings.
  Frontend: `pages/accounting/{ExpensesPage, ExpenseDialog (one Idempotency-Key per dialog),
  CashClosingPage, FinanceReportPage, useAccounting}`, `types/accounting.ts`, sidebar খরচ / ক্যাশ
  ক্লোজিং / আর্থিক রিপোর্ট (admin/billing; new `wallet`/`coins`/`pie` icons). Tests: 107 passing (3 new
  in `apps/accounting/tests/test_accounting.py`). Ruff/black/migrations/OpenAPI clean (0 errors).
  Verified with Playwright as a billing user: add expense ৳150 (no void button for billing) →
  cash page ৳1,100 received / ৳150 spent / ৳950 expected → counted ৳900 shows −৳50 → closed →
  history row; finance report Dec: invoiced ৳2,400, profit ৳2,250, dues ৳2,100 with an October
  invoice in the 31–60 bucket; no console errors.
- Next suggested: resellers + commission (needs the user's commission rules), client timeline
  (bills, payments, tickets, work orders per customer), CSV export for finance reports.

- Client timeline + call log + follow-ups (PRD §4.3 P1 "ক্লায়েন্ট টাইমলাইন (বিল, পেমেন্ট, টিকেট,
  কল, SMS), কল লগ, ফলো-আপ রিমাইন্ডার"). New `crm.CallLog` (migration `crm/0004`; public_id,
  customer PROTECT, direction inbound/outbound, summary, follow_up_at, follow_up_done_at,
  created_by; never edited — only the follow-up is closed once). `apps/crm/timeline.py`
  `customer_timeline(customer, before, limit=100)`: merges invoices, successful payments,
  adjustments, ticket open/close, work orders, connection `StatusHistory`, calls and SENT
  `notifications.Message` (channel + subject only, **never the body**), newest first; each source
  capped at `limit` on its own (customer, time) index; paging by `before` (exclusive). API
  (`apps/crm/call_views.py`, roles admin/billing/support like the customer API):
  `GET /api/v1/crm/customers/<public_id>/timeline/?before=`; `/api/v1/crm/calls/` list/create
  (`?customer=`, `?follow_up=due` = my open follow-ups due by end of today; follow-up time must be in
  the future) + `done` (caller or admin only). Audited (`create`, `follow_up_done`). Read-only
  admin. Frontend: `pages/customers/timeline/{CustomerTimelineTab (new "টাইমলাইন" tab, coloured
  dots, links, "আরও দেখুন" infinite paging), LogCallDialog, FollowUpsWidget (dashboard, gated
  admin/billing/support, hidden when empty), useTimeline}`; types `CallLog`, `TimelineItem`.
  Also fixed undefined Tailwind class `text-text-muted` (no such colour; rendered unstyled) →
  `text-navy/50` in `format.tsx` and recent pages. Tests: 109 passing (2 new in
  `apps/crm/tests/test_timeline.py`). Ruff/black/migrations/OpenAPI clean. Verified with Playwright:
  customer timeline shows connection activation → invoice → payment → ticket → work order → logged
  call in order; follow-up appears on the dashboard and disappears after "সম্পন্ন"; no console errors.
- Next suggested: resellers + commission (needs the user's rules), finance CSV export; still
  blocked: V-SOL OIDs, SMS provider, CLI adapter sample output, mobile apps.

- Usage + traffic graph + top users (PRD §5.2 P0 "মাসিক ইউজেজ ও ট্রাফিক গ্রাফ (RADIUS accounting
  থেকে), টোপ ইউজার" — found unbuilt while re-scanning the PRD's P0 list). New
  `monitoring.UsageDaily` (migration `monitoring/0008`; connection PROTECT, Asia/Dhaka `day`,
  bytes_in = customer upload, bytes_out = customer download; unique(connection, day)).
  `sync_radius_sessions` now adds each session's counter growth since the previous sync to the day
  of the reading (`stopped_at`/`updated_at`/now), so long sessions spread over the days they were
  used; a smaller counter than last time = NAS counter reset → the new value is the delta; first
  sight of a session counts its whole counter on that day (approximation). `apps/monitoring/
  usage.py`: `connection_usage(conn, month)` (every day of the month up to today, zero-filled, +
  last 12 months totals via TruncMonth), `top_users(month, limit)`. API (admin/noc/support):
  `GET /api/v1/monitoring/usage/<connection public_id>/?month=YYYY-MM`,
  `GET /api/v1/monitoring/usage/top/?month=&limit=` (max 100; bad month → 400). Frontend: new
  `components/charts/UsageBars.tsx` (hand-rolled SVG — no chart lib in package.json; follows the
  dataviz skill: palette #1A73A8 download / #C46A12 upload **validated** with the skill's
  `validate_palette.js` (the brand #08648A failed its chroma floor), ≤24px columns, 4px rounded top,
  2px gap between stacked segments, hairline grid, one byte axis, legend, per-column hover
  tooltip); `pages/connections/UsageSection` on connection detail (month picker, totals, graph ⇄
  table toggle as the accessible table view); `pages/reports/TopUsersPage` (`/reports/usage`,
  sidebar "ডাটা ব্যবহার", `activity` icon); `formatBytes()` extracted in format.tsx. Tests: 110
  passing (1 new `apps/monitoring/tests/test_usage.py`: growth per day, no-growth resync, counter
  reset, unknown user ignored, API month/RBAC). Ruff/black/migrations/OpenAPI clean. Verified with
  Playwright (4 seeded days + 2 real syncs): chart + tooltip, table toggle, top users ranked
  rahim 36.5 GB > karim 8.8 GB > salma 1 GB; no console errors.
- Next suggested (P0 gaps, in order): invoice/receipt PDF (PRD §4.2), customer CSV import/export
  (§4.1), plan upgrade/downgrade with pro-rata (§4.1), Terminated status, ticket attachments.

- Invoice + money receipt PDF (PRD §4.2 P0 "রিসিপ্ট/ইনভয়েস PDF"). **Deviation: no server-side PDF
  library** — WeasyPrint/ReportLab need extra system packages (Pango/HarfBuzz) for correct
  Bengali conjunct shaping, so the PDFs are print-optimised pages saved through the browser's
  print dialog ("Save as PDF"); confirmed with Chromium `page.pdf()` that the text extracts
  correctly. Backend: `settings.COMPANY` (env `COMPANY_NAME/ADDRESS/PHONE/EMAIL/BIN`, `.env.example`)
  served by `GET /api/v1/core/company/` (any authenticated user; new `apps/core/urls.py` mounted at
  `core/`). `InvoiceSerializer` gained `issued_at`, `customer_name/code/phone/address`,
  `pppoe_username`; `PaymentDetailSerializer` gained `customer_name/code/phone`, `trx_id` (from
  `gateway_txn`, null for cash; `select_related` added). Frontend `pages/print/{PrintShell (A4
  sheet, company header, toolbar hidden with `print:hidden`), InvoicePrintPage, ReceiptPrintPage,
  useCompany}`. Routes `/invoices/:id/print` and `/payments/:id/receipt` sit inside `RequireAuth`
  but outside `AppLayout`. The receipt is refused unless the payment is `success`. Links are on the
  invoice and payment detail pages. `@page { size: A4; margin: 12mm }` is in index.css. Line
  items use a div grid, not `DataTable`: an A4 print width is below `md`, so DataTable would print
  as mobile cards. Tests: 111 passing (existing invoice/payment detail tests extended + new
  `test_company_info_for_print`). Ruff, black, migrations and OpenAPI checks are clean. Verified
  with Playwright: invoice print page with company, customer, lines and dues; print-media render
  and A4 PDF; receipt with allocation; no console errors.
- Next suggested: customer CSV import/export (PRD §4.1), plan change with pro-rata, Terminated
  status, ticket attachments; resellers still need the user's commission rules.

- Customer CSV import/export (PRD §4.1 P0 "বাল্ক ইমপোর্ট/এক্সপোর্ট (CSV/Excel)"). CSV only: Excel
  opens and saves it ("CSV UTF-8"), and .xlsx parsing would add a dependency for little gain.
  `apps/customers/csv_io.py`:
  - `export_csv(qs)` writes a UTF-8 BOM, the customer fields, zone name, status, PPPoE usernames
    and plan names. **NID is never exported.** Soft-deleted customers are excluded. Cells starting
    with `= + - @` tab or CR get an `'` prefix to block CSV/formula injection.
  - `import_csv(raw, commit)` is **create-only and all-or-nothing**. Every row is validated through
    `CustomerSerializer`, with an in-file duplicate code check and zone lookup by name
    (case-insensitive, must already exist). It only writes, in one transaction, when `commit` is
    true and there are no errors. The `'` guard is stripped again on import, so files round-trip.
    Limits: 2 MB, 5000 rows, UTF-8 (BOM ok). Required columns: `customer_code, name, phone`.
    Blank lines are skipped. Row numbers in errors count the header as line 1. At most 200
    errors are returned.
  - API: `GET /api/v1/customers/export/?search=&status=` (admin/billing; audited `export` with the
    count and filters) and `POST /api/v1/customers/import/` (multipart `file`, `commit`; admin
    only; audited `import` when rows were created; file-level problems → 400 `detail` code).
    `CustomerViewSet.allowed_roles` is now a per-action property.
  - Frontend: `api/client.ts` `api()` accepts a `FormData` body, plus a new `downloadFile(path,
    name)` that sends the JWT. `pages/customers/ImportCustomersDialog` is two steps: "যাচাই করুন"
    is a dry run listing row errors, and "ইমপোর্ট করুন" is enabled only after a clean check.
    "CSV এক্সপোর্ট" and "CSV ইমপোর্ট" buttons are on the customers list (export uses the current
    search).
  - Tests: 113 passing (2 new in `apps/customers/tests/test_csv.py`). Ruff, black, migrations and
    OpenAPI checks are clean.
  - Verified with Playwright: a bad file shows 2 row errors with import disabled; a good file
    imports 2 rows and the list refreshes; the export download contains Bengali names and zone;
    no console errors.
- Next suggested: plan change with pro-rata (PRD §4.1), Terminated status, ticket attachments,
  customer documents/geo-location.

- Terminated status + plan change with pro-rata (PRD §4.1 P0).
  - **Terminated:** new `Connection.Status.TERMINATED` (migration `connections/0004`).
    - `connections.services.terminate` only accepts a **disconnected** connection with **no open
      invoices**. Dues must be collected, or waived through an approved adjustment, first.
    - It deactivates the connection's MACs and unbinds its ONUs, so the hardware can be reused.
    - Provisioning removes the user from the devices, as for disconnected.
    - `POST /connections/<id>/terminate/` requires `reason`, is admin only, returns 409 with the
      cause, and is audited.
    - It is final: no action leaves `terminated`, and `macs/` returns 409.
    - Frontend: "স্থায়ীভাবে বন্ধ করুন" (admin only) on a disconnected connection, with a warning in
      the confirm dialog; badge `terminated`.
  - **Plan change:**
    - `billing.Invoice.kind` regular/prorata (migration `billing/0004_invoice_kind`). The
      unique (connection, month) constraint now only applies to `regular`; `generate_invoice`
      filters on regular.
    - New `connections.PlanChange` (AppendOnly, migration `0005`): from/to plan, days
      remaining/in month, signed `prorata_amount`, invoice/adjustment FK, reason, changed_by.
      Registered in admin read-only.
    - Service `apps/billing/prorata.py`:
      - `quote()` and `change_plan()`, row-locked. Allowed only for pending/active/suspended;
        refuses the same plan or an inactive plan.
      - If the month's regular invoice exists: difference = (new − old price) × days left
        (today included) / days in month, plus the VAT difference at each price's own rate.
      - Upgrade: a separate `prorata` invoice `INV-YYYYMM-<conn>-P<n>`, due in 10 days, with a
        ledger debit; payments, dues and auto-suspend treat it like any bill.
      - Downgrade: a pending `credit_note` Adjustment on the regular invoice. Like every credit,
        it only reaches the ledger after another admin approves it (maker-checker).
      - No regular invoice yet this month: nothing is billed; the next monthly invoice uses the
        new plan.
      - Re-syncs the NAS/RADIUS profile if active or suspended.
    - Plan can no longer be changed through PATCH (400, use the action).
    - API (admin/billing): `GET /connections/<id>/plan-quote/?plan=`,
      `POST .../change-plan/` {plan, reason} (audited `change_plan`), `GET .../plan-changes/`.
    - Frontend: `pages/connections/plan/{ChangePlanDialog (live server quote: days, charge or
      credit), PlanChangesSection, usePlanChange}` on connection detail (admin/billing).
  - Tests: 117 passing (1 new terminate test in `apps/connections/tests/test_api.py`, 3 new in
    `apps/billing/tests/test_prorata.py`: exact amounts incl. VAT, monthly job uniqueness, next
    month at the new price, downgrade credit pending, unbilled month, refusals, API RBAC, PATCH
    blocked, history). Ruff, black, migrations and OpenAPI checks are clean.
  - Verified with Playwright: on Dec 7, 10M (৳500) → 20M (৳800) quoted 25/31 days, ৳254.04;
    confirmed → pro-rata invoice P1 + history row; disconnect → terminate refused with the
    unpaid-dues toast; no console errors.
- Next suggested: ticket attachments + customer documents/geo-location (PRD §4.1/§4.3; need
  file storage); resellers still need the user's commission rules.

- Customer documents + geo-location, ticket attachments (PRD §4.1 "জিও-লোকেশন, অ্যাসেট/ডকুমেন্ট
  আপলোড", §4.3 "নোট/অ্যাটাচমেন্ট").
  - **Upload infrastructure** `common/uploads.py`:
    - The type comes from the first bytes, not the name or Content-Type. Allowed: JPEG, PNG,
      WEBP, PDF; anything else, including SVG/HTML, gets 400. Size limit `UPLOAD_MAX_MB`
      (default 5).
    - Stored as `<prefix>/<yyyy>/<mm>/<uuid>.<ext>`. The client's name is kept for display only;
      Django already strips path parts from it.
    - Settings `MEDIA_ROOT` and `UPLOAD_MAX_MB` (+ `.env.example`); docker-compose has a `media`
      volume on `api`.
    - **MEDIA_ROOT is never served** (no URL route; `/media/` returns 404). Downloads only go
      through role-checked views, as attachments with `nosniff`, a `default-src 'none'` CSP and
      `no-store`.
  - **Customer documents:** `customers.CustomerDocument` (migration `customers/0002_geo_documents`;
    kind nid/photo/agreement/other, note, uploaded_by, soft delete).
    - API `/api/v1/customers/documents/`: `?customer=` list (no filter → empty), multipart create,
      `download/`, DELETE = soft and admin only. Roles admin/billing/support.
    - Audited `create`/`delete`/**`download`** (NID scans are sensitive).
    - The router registers `documents` before the customer `""` prefix, otherwise "documents"
      would be read as a customer id.
  - **Location:** `Customer.latitude`/`longitude` (Decimal 9,6). Both or neither, range-checked in
    `CustomerSerializer.validate`.
  - **Ticket attachments:** `crm.TicketAttachment` (migration `crm/0005`, never deleted).
    - `GET/POST /crm/tickets/<id>/attachments/` (STAFF_ROLES, audited `attach`). Each upload adds
      a "ফাইল যুক্ত: <name>" note to the ticket timeline.
    - `GET /crm/attachments/<id>/download/` (audited; technicians get 403).
  - Read-only admins exclude `file`. `ENUM_NAME_OVERRIDES` for the document kind keeps OpenAPI at
    7 warnings.
  - Frontend:
    - `pages/customers/documents/{CustomerDocumentsTab, UploadDocumentForm, useDocuments}` (new
      "ডকুমেন্ট" tab; download through the JWT `downloadFile`; admin-only delete with a confirm).
    - `pages/customers/location/{LocationFields ("বর্তমান লোকেশন নিন" uses the browser's
      geolocation), LocationDialog}`, used on the create form and the info tab, with an
      OpenStreetMap link.
    - `pages/tickets/attachments/AttachmentsSection` on ticket detail.
    - New `components/ui/FileSize`.
  - Tests: 120 passing (3 new in `apps/customers/tests/test_documents.py`: content-sniffing
    rejects fake PNG/EXE, size limit, random path under MEDIA_ROOT, byte-exact download with
    security headers, RBAC (noc/technician/anonymous refused), soft delete, download audit, geo
    validation, attachment timeline note). Ruff, black, migrations and OpenAPI checks are clean.
  - Verified with Playwright (geolocation granted in the browser context): location saved +
    map link; fake PNG rejected with a toast; NID PNG uploaded and downloaded byte-identical;
    PDF attached to a ticket and the timeline note shown; `/media/` 404; no console errors.
- Next suggested: all PRD §4 P0 items found so far are built. Remaining: resellers + commission
  (needs the user's rules), hardware verification (MikroTik/FreeRADIUS/bKash sandbox, V-SOL OIDs),
  SMS (provider), mobile apps (Phase 2), frontend leftovers (i18n file, FilterBar sheet, Storybook).

- Ticket context panel + billing cycles by activation date.
  - **Ticket context** (PRD §4.3 P0 "টিকেটের সাথে সংযোগের লাইভ স্ট্যাটাস"): `apps/crm/ticket_context.py`
    `ticket_context(ticket)` — customer, connections (only `ticket.connection` if set, else all
    non-terminated) with status, plan, live online status, last seen, device sync state, NAS health,
    last RADIUS session (IP, MAC, mismatch), bound ONUs (status, rx dBm, OLT health, PON), open
    alerts on those devices/ONUs, an ongoing PON incident; dues (balance, open invoices, oldest due).
    Outage master tickets return `customer: null`. `GET /api/v1/crm/tickets/<id>/context/`
    (STAFF_ROLES; technician 403). Frontend `pages/tickets/context/{TicketContextPanel,
    ConnectionContextCard,useTicketContext}` (refetch 60 s) on ticket detail.
  - **Billing cycles** (PRD §4.2 P0 "অ্যাক্টিভেশন তারিখ ভিত্তিক বিলিং সাইকেল"): `apps/billing/cycles.py`
    (`Cycle`, `cycle_starting`, `cycle_for`, `first_billing_day`); `Invoice.period_start/period_end`
    (migration `billing/0005`); `generate_invoice` bills the cycle starting on `billing_day` in the
    month, due = cycle start + DUE_DAYS; new `generate_due_invoices(today)` + daily beat. Setting
    `BILLING_CYCLE` (default calendar = old behaviour; `.env.example`). Pro-rata now counts days left
    in the connection's cycle. Invoice detail + print show "সময়কাল".
  - Tests: 123 passing (`apps/crm/tests/test_ticket_context.py`, `apps/billing/tests/test_cycles.py`).
    Ruff/black/migrations/OpenAPI clean. Verified with Playwright: ticket shows outage banner, NAS,
    session, ONU low-signal alert, dues; invoice period 15 Nov – 14 Dec; no console errors.
- Next suggested: zone/POP management UI (P1), customer invoice email (no SMS provider yet), network
  map (P1). Blocked on the user: reseller commission rules, SMS provider, hardware verification.

- Zone / POP management (PRD §4.1 P1 "মাল্টি-ব্রাঞ্চ/জোন ও POP ম্যানেজমেন্ট"). No model change (the `Zone`
  tree already existed: branch → pop → area). `apps/customers/zones.py`: `descendant_ids`,
  `validate_parent` (a branch holds POPs/areas, a POP holds areas, an area
  nothing; no cycles; type change refused if existing children no longer fit), `zone_stats()`
  (customers, active connections, devices, open-invoice dues, rolled up to ancestors; a few
  aggregate queries, tree walked in Python since zones are few), `delete_zone` (only empty zones).
  API `/api/v1/customers/zones/` (`zone_views.ZoneViewSet`, unpaginated): read for office roles +
  technician (technician gets `stats: null`), write admin only, audited; delete 409 when not empty;
  duplicate name under the same parent 400. `?zone=<id>` on `/customers/` and `/customers/export/`
  includes the zone's descendants. Zones are exposed by internal `id` (existing `Customer.zone` and
  `Device.zone` already use the pk). Frontend: `hooks/useZones.ts` (`flattenZones` with path),
  `components/ui/ZoneSelect.tsx`, `pages/zones/{ZonesPage,ZoneDialog}` (`/zones`, sidebar "জোন / POP",
  new `mapPin` icon), zone picker on the customer form, zone filter on the customer list (URL
  `?zone=`, zone names link there), `CustomerZoneField` on the info tab (move customer, audited
  PATCH). Tests: 125 passing (`apps/customers/tests/test_zones.py`). Ruff/black/migrations/OpenAPI
  clean. Verified with Playwright: create POP under a branch, branch-under-POP refused, non-empty
  delete refused, branch filter shows only its customers, move customer → counts update, 390px cards.
- Next suggested: customer invoice email (no SMS provider yet), network map (customers with
  location + devices, P1), zone filter on connections/devices lists. Blocked on the user: reseller
  commission rules, SMS provider, hardware verification.

- Customer notifications (PRD §4.2 P0 "SMS/WhatsApp/ইমেইল নোটিফিকেশন"; email now, SMS once a provider
  adapter is added to `NOTIFICATION_CHANNELS` — no caller changes needed).
  `apps/notifications/customer.py` `notify_customer(customer, event, ctx, dedupe_ref)`: queues one
  `Message` per channel in `CUSTOMER_NOTIFY_CHANNELS` that has an adapter and an address on the
  customer (email → `email`, sms → `phone`); delivery/retries/dead letter unchanged (`send_message`).
  New `Message.dedupe_key` ("<event>:<ref>", partial unique with channel; migration
  `notifications/0002`) so re-run jobs never send twice; blank for staff resends. Events (enable via
  `CUSTOMER_NOTIFY_EVENTS`): `invoice_issued` (from `generate_invoice`, new invoices only),
  `payment_received` (from `settle_payment`), `due_reminder` (beat 10:00 daily,
  `DUE_REMINDER_DAYS`=3 before due, once per invoice), `suspended` (from `suspend_overdue`, per history
  row). Templates in `templates.py` (Bengali, short = future SMS text). **Pay-link tokens are never
  put in a message** (bodies are stored; PayLink keeps only the hash). `render(code, /, **ctx)` —
  positional-only because ctx has a `code` key. API: `GET /api/v1/notifications/messages/?status=
  &channel=&template=&customer=&audience=customer&search=` (admin/billing/support; no body in the
  list), `POST .../<id>/retry/` (admin, failed only → 409, audited), `POST /api/v1/billing/invoices/
  <id>/notify/` (admin/billing, resend, 409 if no address/channel, audited). Env vars in
  `.env.example`. Frontend: `pages/notifications/MessagesPage` (`/notifications`, গ্রাহক/ব্যর্থ/সব tabs,
  retry for admin; sidebar "নোটিফিকেশন", new `mail` icon), `pages/invoices/SendInvoiceButton` on
  invoice detail, badges queued/sent. Tests: 128 passing (`apps/notifications/tests/
  test_customer_notify.py`). Ruff/black/migrations/OpenAPI clean. Verified with Playwright + the
  file email backend: invoice email with correct Bengali subject/body, resend, failed → retry → sent;
  no console errors.
- Next suggested: network map (customers with location + devices, P1), zone filter on
  connections/devices, CSAT after ticket close (P1). Blocked on the user: reseller commission
  rules, SMS provider, hardware verification.

## 10. Frontend architecture (what exists, what to build next)
Stack: Vite + React 18 + TypeScript (strict) + Tailwind + TanStack Query + React Router.
Dev: `npm run dev` (proxies `/api` to `localhost:8000`, see `vite.config.ts`). Env:
`VITE_API_BASE_URL` (default `/api/v1`), see `.env.example`.

Design system (PRD §12, tokens in `tailwind.config.js` matching §12.5.1 exactly):
- `components/ui/`: Icon, Button, StatusBadge (the ONLY place status colors are chosen —
  never hardcode a status color elsewhere), format.tsx (Money/DateText/MacText), States.tsx
  (Skeleton/EmptyState/ErrorState — every data view must use these three), Toast, FormField/
  TextInput/Select, Dialog/ConfirmDialog, Tabs, StatCard, PermissionGate.
- `components/table/`: DataTable (the only place a `<table>` tag may appear — row height 40px,
  sticky header, numbers right-aligned+tabular-nums, see PRD §12.6), Column<T> type, Pagination,
  FilterBar. A new page defines only its `columns` array (see `pages/customers/columns.tsx`).
- `components/layout/`: AppLayout (navy Sidebar + Topbar + content), PageHeader, RequireAuth
  (route guard, redirects to /login).
- `api/client.ts`: fetch wrapper, JWT header, one silent refresh-token retry on 401.
  `api/auth.ts`: login/logout/me. `hooks/useAuth.tsx`: session context. `hooks/usePaginatedQuery.ts`:
  wraps TanStack Query + page/search state for any `/x/?page=&search=` list endpoint.
- Every page folder: `XxxPage.tsx` only composes; `columns.tsx` / `useXxx.ts` hold the rest
  (PRD §11.1 layering applies to frontend too).

Built: `/login`, `/` (dashboard, 4 StatCards), `/customers` (list+search, CSV import/export, new, detail with
তথ্য (+location)/টাইমলাইন/বিল/সংযোগ/টিকেট/ডকুমেন্ট tabs), `/connections` (list, new/create form, detail with
activate/suspend/disconnect via ConfirmDialog+reason, MAC list), `/invoices` (list, detail with
line items), `/payments` (list, detail with allocated invoices), `/tickets` (list, new/create form, detail
with comment box + status dropdown + timeline), `/leads` (list+search, new/create form, detail
with convert-to-customer action), `/plans` (list, new/create form, detail with price-history +
add-price `Dialog`), `/network/devices` (list+search, new/create form, detail), `/network/
credentials` (list + create `Dialog`), `/staff` (list, create `Dialog`, edit `Dialog`: roles +
activate/deactivate), public `/pay/:token` + `/payment/result` (customer self-pay, no login), `/network/onus` (list,
detail with connection binding + signal history), PON ports on OLT device detail, `/monitoring/incidents` (list + detail with affected connections), `/reports/downtime` (SLA report); connections list/detail show live online status + status history, `/work-orders` (list + detail with assign/start/complete/cancel; sections on ticket and lead detail), `/accounting/expenses`, `/accounting/cash`, `/reports/finance`, `/reports/usage` (top users) + usage graph on connection detail, `/invoices/:id/print` + `/payments/:id/receipt` (printable, no AppLayout), ticket context panel on ticket detail, `/zones` (branch/POP/area tree with stats; zone picker + filter on customers), `/notifications` (message log + retry), invoice resend button.
Connection create form: `pages/connections/ConnectionForm.tsx` + `ConnectionFormPage.tsx`,
uses new `components/ui/CustomerPicker.tsx` (search-as-you-type) and `hooks/usePlans.ts`;
verified end-to-end with Playwright (customer search/select, plan dropdown, submit → detail page).
Invoice/payment detail pages: `InvoiceSerializer` now nests `lines` (+`connection`); new
`PaymentDetailView`/`PaymentDetailSerializer` (`GET /api/v1/payments/<public_id>/`) nests
`allocations` (invoice + amount) and `received_by`. List pages link `invoice_no`/`paid_at` to the
detail routes `/invoices/:id`, `/payments/:id`. Verified end-to-end with Playwright.
Ticket create form (`/tickets/new`): `pages/tickets/TicketForm.tsx`+`useCreateTicket.ts`, uses
`CustomerPicker` + new `hooks/useTicketCategories.ts` + new `components/ui/FormField.tsx`
`Textarea` export. Lead pages: `/leads` list (search by name/phone — backend
`crm.selectors.leads_queryset` added), `/leads/new` create form, `/leads/:id` detail with a
convert-to-customer action (`CustomerPicker` + `POST .../convert/`). Lead/TicketCategory/Ticket
types moved to `types/crm.ts` (kept `types/index.ts` under the 150-line file limit). Verified
end-to-end with Playwright: ticket create → detail timeline shows the body as the first comment;
lead create → convert → status badge flips to "রূপান্তরিত".
Plan/network/staff admin pages: no backend changes (APIs already existed). New
`types/admin.ts` (Device, CredentialRef, Staff); `Plan` extended with `validity_days`/`prices`.
`pages/plans/{PlansListPage,PlanForm,PlanFormPage,PlanDetailPage,usePlan}`; `pages/network/
{DevicesListPage,DeviceForm,DeviceFormPage,DeviceDetailPage,CredentialsListPage,useDevice}`;
`pages/staff/{StaffListPage,RoleCheckboxes,useStaff}`. Verified end-to-end with Playwright:
credential create → device create → detail; plan create → add price → history updates; staff
create → role toggle → edit dialog role change persists (confirmed in DB directly, since a
Playwright selector ambiguity made the on-screen check misleading — see §9).

Django admin: every model registered (see §8 entry for the full list and per-model rules);
`common/admin.py`'s `ReadOnlyAdminMixin` locks down `AppendOnlyModel`-backed admins.

Toast is now wired into every mutating dialog/form (`ConnectionActionBar`, `TicketDetailPage`
comment+status, `PlanDetailPage` add-price, `CredentialsListPage` create, `StaffListPage`
create + `EditStaffDialog` role-save/activate-deactivate) — see §8 for the final round.

Logo: `assets/brand/logo-mark.svg` + `components/ui/Logo.tsx` (`size`, `variant: mark|full`),
used in `Sidebar` and `LoginPage` — see §8 for details.

Mobile (PRD §12.7): `Sidebar` is a drawer below `lg`, `DataTable` is cards below `md` (full table +
priority-hidden columns at `md`/`lg`), `Dialog` is a bottom sheet below `sm`, `StatCard` grid is
1/2/4 cols, `Tabs` scrolls horizontally instead of wrapping, `FormGrid`/`FormActions` give a form
two columns at `sm`+ with a sticky mobile save bar (applied so far only to `CustomerForm` and
`ConnectionForm` as a reference) — see §8 for the full breakdown and what's still not done.

All standalone page-level forms (customers, connections, plans, devices, leads, tickets) now use
`FormGrid`/`FormActions`. Only the small create `Dialog` forms (plan add-price, credential create,
staff create/edit) are still one column — left that way on purpose, dialogs are `max-w-md`.

Per-page `Column` priority tuning (PRD §12.7) applied to every top-level list page beyond
`InvoicesListPage`: `customers/columns.tsx`, `ConnectionsListPage`, `LeadsListPage`,
`PaymentsListPage`, `PlansListPage`, `DevicesListPage`, `CredentialsListPage`, `StaffListPage`,
`TicketsListPage` — each now marks its identity/link column and primary status column
`priority: 1` (always shown, including the mobile card view), one secondary column `priority: 2`
(visible from `md`/tablet), and least-important columns `priority: 3` (visible only from `lg`/
desktop), instead of the old default-all-priority-1. Nested/embedded tables on detail pages
(customer tabs, invoice line items, payment allocations, plan price history) were left at default
priority — few columns, lower value. No backend change.

`md`-width icon-rail sidebar (PRD §12.7 "ট্যাবলেট: সাইডবার আইকন রেইল (৬৪px)"): `Sidebar` is now a
3-state layout — drawer below `md`, a 64px icon-only rail at `md` (tablet), full-width with labels
at `lg`+ — via overlapping Tailwind breakpoint classes (`md:w-16 lg:w-56`, labels/wordmark/username
`md:hidden lg:inline`/`lg:block`). `Topbar`'s hamburger now only shows below `md` (sidebar is
always visible from `md` on, no drawer needed). New `Icon.tsx` glyphs, one per nav item (home,
user, link, fileText, card, tag, userPlus, package, server, key, shield) — kept the existing
minimal inline-SVG style rather than introducing Font Awesome (PRD §12.1 names FA, but switching
every existing `Icon` call site is an unrelated, higher-risk change not requested); each rail icon
carries a `title`/implicit accessible name via the `NavLink`'s own text content for a11y. Frontend
lint+build clean. Verified end-to-end with Playwright, logged in as admin at 3 widths: 800px
(tablet — icon rail, logo mark only, active-item highlight), 1440px (desktop — full labels +
wordmark + username), 360px (mobile — drawer with icons+labels, opens/closes via hamburger) — no
console errors beyond the pre-existing favicon 404.

NOT built yet (do these next, in roughly this order):
- Bengali i18n file (text is inline Bengali in components right now, not centralized —
  PRD §11.1 says texts belong in an i18n file; revisit if English is ever needed)
- `FilterBar` as a bottom-sheet-with-button (current flex-wrap layout already reflows acceptably,
  low priority)
- Storybook (PRD §11.6, marked P2 — lowest priority)

## 9. Pitfalls already hit (avoid repeating)
- `black` reformats lines; scripted string replacements after formatting may silently not match —
  re-check the file (this once left `password_ref` as CharField(100), which breaks on Postgres).
- `transaction.on_commit` callbacks don't run in pytest by default: use the
  `django_capture_on_commit_callbacks(execute=True)` fixture.
- Catching `IntegrityError` inside a request/test transaction: wrap the write in its own
  `transaction.atomic()` or the outer transaction breaks.
- Queryset `.update()` does not refresh in-memory instances — update the instance too or refresh.
- `config/settings/base.py` requires env `DJANGO_SECRET_KEY` and `FIELD_ENCRYPTION_KEY`;
  `test.py` sets defaults for the key and `NETWORK_PROVISIONERS=fake` before importing base.
- RADIUS DB alias exists only when `radius` is in `NETWORK_PROVISIONERS`; `common.db_router`
  blocks migrations on it (it is written with raw SQL to the standard FreeRADIUS schema).
- Never trust bKash callback query params; never blind-fail a bKash payment without Query.
- Ruff excludes `*/migrations/*`; don't hand-edit generated migrations for style.
- A `/** ... */` block comment containing a literal `*/` substring (e.g. a path like
  `apps/*/serializers.py`) breaks TypeScript parsing — write it some other way.
  `className={fixedClass} {...props}` puts `fixedClass` LAST if props has no className, but a
  passed-in `className` prop overrides it entirely unless the component merges them itself
  (see `components/ui/FormField.tsx`'s `TextInput`/`Select`).
  A Tailwind class built with a template literal (`` `text-${align}` ``) is invisible to
  Tailwind's scanner — write complete class names and pick between them at runtime instead
  (see `components/table/DataTable.tsx`).
- When screenshot-testing a React page with Playwright, `waitForLoadState('networkidle')`
  can fire before React has repainted with the resolved query state — wait for actual content
  (`page.waitForSelector('text=...')`) before taking the screenshot, not just network idle.
- Never use pysnmp `prettyPrint()`/`str()` for OIDs — they may come back MIB-resolved
  (`SNMPv2-SMI::enterprises...`); use `asTuple()`/`get_oid()` (see `integrations/olt/snmp.py`).
  Fake-client tests can't catch transport quirks: use `integrations/tests/snmp_agent.py`.
- Admin mixins used on both `ModelAdmin` and inlines must accept `has_add_permission(request,
  obj=None)` — inlines pass `obj`; a list-page check won't catch it, open a change page.
- There is NO prettier config in `frontend/`: a bare `npx prettier --write` reformats with
  defaults (double quotes, 80 cols) and churns unrelated files. Don't run it on existing files;
  if you must, use `npx prettier --single-quote --print-width 120` on your new files only.
- `components/ui/FormField.tsx`'s `FormField` wraps its children in an outer `<label>`. A
  Playwright selector like `label:has-text("support") input` also matches that outer field
  label (whose text includes every option's label concatenated), and since the legacy
  `page.click()` API isn't strict-mode it silently clicks the first element instead of erroring
  — this looks like a real role-selection bug until you check the DB. Select by exact text or a
  scoped class (e.g. `label.flex.items-center`) instead.
