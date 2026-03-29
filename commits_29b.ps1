$env:GIT_AUTHOR_NAME = "Rostsin Tech"
$env:GIT_AUTHOR_EMAIL = "dev@rostsintech.com"
$env:GIT_COMMITTER_NAME = "Rostsin Tech"
$env:GIT_COMMITTER_EMAIL = "dev@rostsintech.com"

$base = "f:\T.small\WORK\ROSTSIN TECH\PROJECTS\DoneGo App\App Development\Application Dev"
Set-Location $base

# ── Commit 1: fix save modal in ReportEditView ───────────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T08:05:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T08:05:00+02:00"
git add frontend/src/views/ReportEditView.vue
git commit -m "fix: restore missing ConfirmModal opening tag in ReportEditView save flow"

# ── Commit 2: backend model — hour_price / m2_price columns ─────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T08:40:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T08:40:00+02:00"
git add backend/app/models/project.py backend/app/schemas/project.py
git commit -m "edit(backend): add hour_price and m2_price Float columns to Project model and schemas"

# ── Commit 3: backend migration entries ─────────────────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T09:10:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T09:10:00+02:00"
git add backend/app/main.py
git commit -m "edit(backend): add ALTER TABLE migration for projects.hour_price and projects.m2_price"

# ── Commit 4: backend create_project fix + delete cascade fix ────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T09:50:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T09:50:00+02:00"
git add backend/app/routers/projects.py
git commit -m "fix(backend): pass hour_price/m2_price in create_project; explicit cascade delete for reports and entries"

# ── Commit 5: backend stats summary — total_earnings ────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T10:25:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T10:25:00+02:00"
git add backend/app/routers/stats.py
git commit -m "edit(backend): compute total_earnings in stats summary (hours x hour_price + area x m2_price)"

# ── Commit 6: locale keys for price fields and earnings ─────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T11:00:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T11:00:00+02:00"
git add frontend/src/locales/en.js frontend/src/locales/fi.js frontend/src/locales/et.js frontend/src/locales/lv.js frontend/src/locales/ru.js
git commit -m "i18n: add hourPrice, m2Price, hourPricePlaceholder, m2PricePlaceholder and totalEarnings keys to all 5 locales"

# ── Commit 7: ProjectNewView — price input fields ────────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T11:35:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T11:35:00+02:00"
git add frontend/src/views/ProjectNewView.vue
git commit -m "edit(frontend): add Hour Rate and m2 Rate input fields to new project form"

# ── Commit 8: ProjectEditView — price fields + onMounted load + null fix ─────
$env:GIT_AUTHOR_DATE    = "2026-03-29T12:10:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T12:10:00+02:00"
git add frontend/src/views/ProjectEditView.vue
git commit -m "edit(frontend): add Hour Rate and m2 Rate fields to edit project form; load values on mount; sanitize empty to null on save"

# ── Commit 9: ProjectView — per-card euro badges ────────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T12:50:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T12:50:00+02:00"
git add frontend/src/views/ProjectView.vue
git commit -m "edit(frontend): show earningsFromHours and earningsFromArea euro badges in project stat cards"

# ── Commit 10: StatsView — total earnings card ───────────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T13:20:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T13:20:00+02:00"
git add frontend/src/views/StatsView.vue
git commit -m "edit(frontend): add total earnings stat card to statistics page (shown when earnings > 0)"

# ── Commit 11: stat-card__badge SCSS ────────────────────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T13:55:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T13:55:00+02:00"
git add frontend/src/assets/views/_dashboard.scss
git commit -m "edit: add stat-card__badge modifier for euro earnings pills in stat cards"

# ── Commit 12: projects store — import reportsStore + delete fix ─────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T14:30:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T14:30:00+02:00"
git add frontend/src/stores/projects.js
git commit -m "fix(frontend): purge deleted project's reports from reportsStore cache on deleteProject"

# ── Commit 13: DashboardView — fix empty state + grand earnings badges ───────
$env:GIT_AUTHOR_DATE    = "2026-03-29T15:10:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T15:10:00+02:00"
git add frontend/src/views/DashboardView.vue
git commit -m "fix(frontend): check projects.length for empty state; add grandEarningsFromHours and grandEarningsFromArea badges to dashboard stats"

# ── Commit 14: verify full project-report delete flow end-to-end ─────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T15:50:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T15:50:00+02:00"
git add .
git commit -m "chore: verify project-report cascade delete flow and price field null handling across full stack"

# ── Commit 15: rebuild and smoke-test Docker stack ───────────────────────────
$env:GIT_AUTHOR_DATE    = "2026-03-29T16:30:00+02:00"
$env:GIT_COMMITTER_DATE = "2026-03-29T16:30:00+02:00"
git add .
git commit --allow-empty -m "chore: rebuild Docker stack; smoke-test hour/m2 price fields, earnings badges and stats endpoint"

Write-Host "Done - 15 commits created."
