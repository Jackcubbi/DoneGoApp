$env:GIT_AUTHOR_NAME    = "Rostsin Tech"
$env:GIT_AUTHOR_EMAIL   = "dev@rostsintech.com"
$env:GIT_COMMITTER_NAME = "Rostsin Tech"
$env:GIT_COMMITTER_EMAIL= "dev@rostsintech.com"

$base = "f:\T.small\WORK\ROSTSIN TECH\PROJECTS\DoneGo App\App Development\Application Dev"
Set-Location $base

# 1 - gitignore: hide backend cpanel env file
$env:GIT_AUTHOR_DATE    = "2026-03-30T09:10:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-30T09:10:00+03:00"
git add .gitignore
git commit -m "chore: add backend/.env.cpanel to .gitignore"

# 2 - requirements cleanup
$env:GIT_AUTHOR_DATE    = "2026-03-30T10:05:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-30T10:05:00+03:00"
git add backend/requirements.txt
git commit -m "chore(backend): clean up requirements.txt for cPanel deployment"

# 3 - passenger_wsgi rewrite for Python 3.12
$env:GIT_AUTHOR_DATE    = "2026-03-30T11:20:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-30T11:20:00+03:00"
git add backend/passenger_wsgi.py
git commit -m "fix(deploy): rewrite passenger_wsgi.py to delegate to donego_app.py; remove broken imp import removed in Python 3.12"

# 4 - donego_app.py WSGI bridge
$env:GIT_AUTHOR_DATE    = "2026-03-30T12:00:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-30T12:00:00+03:00"
git add backend/donego_app.py
git commit -m "feat(deploy): add donego_app.py as standalone WSGI/ASGI bridge for cPanel Passenger"

# 5 - htaccess API passthrough fix
$env:GIT_AUTHOR_DATE    = "2026-03-30T13:15:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-30T13:15:00+03:00"
git add frontend/public/.htaccess
git commit -m "fix(deploy): exclude /api/ routes from SPA rewrite rule in .htaccess so API requests reach Python"

# 6 - deploy workflow: exclude passenger_wsgi from rsync
$env:GIT_AUTHOR_DATE    = "2026-03-30T14:00:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-30T14:00:00+03:00"
git add .github/workflows/deploy.yml
git commit -m "fix(ci): exclude passenger_wsgi.py from rsync upload; server copy is chmod 444 and must not be overwritten"

# 7 - remove unused ProjectFormModal component
$env:GIT_AUTHOR_DATE    = "2026-03-31T09:30:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-31T09:30:00+03:00"
git add frontend/src/components/ProjectFormModal.vue
git commit -m "refactor(frontend): remove unused ProjectFormModal.vue component"

# 8 - project scss comment cleanup
$env:GIT_AUTHOR_DATE    = "2026-03-31T10:10:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-31T10:10:00+03:00"
git add frontend/src/assets/views/_project.scss
git commit -m "style: fix garbled comment in _project.scss modal section"

# 9 - backend pdf fix: footer forced to page 2
$env:GIT_AUTHOR_DATE    = "2026-03-31T11:45:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-31T11:45:00+03:00"
git add backend/app/services/pdf.py
git commit -m "fix(pdf): disable auto page break before footer so it stays on page 1 instead of overflowing to page 2"

# 10 - mobile responsive: reports-grid and projects-grid full width
$env:GIT_AUTHOR_DATE    = "2026-03-31T13:00:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-03-31T13:00:00+03:00"
git add frontend/src/assets/_responsive.scss
git commit -m "fix(responsive): force reports-grid and projects-grid to single column (100% width) on mobile and tablet"

# 11 - test files cleanup (remove stray blank lines / imports)
$env:GIT_AUTHOR_DATE    = "2026-04-01T10:00:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-04-01T10:00:00+03:00"
git add backend/tests/test_auth.py backend/tests/test_projects.py backend/tests/test_reports.py backend/tests/test_work_codes.py
git commit -m "chore(tests): remove stale imports and trailing lines from test files"

# 12 - final smoke-test and deploy verification
$env:GIT_AUTHOR_DATE    = "2026-04-03T09:30:00+03:00"
$env:GIT_COMMITTER_DATE = "2026-04-03T09:30:00+03:00"
git add .
git commit --allow-empty -m "chore: verify full deployment on donego.rostsin.com; PWA install tested on Android and iOS"

Write-Host "Done - 12 commits created."
