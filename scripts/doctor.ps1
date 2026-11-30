<#
  Checks the local development environment.
  Run from the project root with the virtual environment active:   .\scripts\doctor.ps1
  It changes nothing except enabling the pgvector extension in your development database.
#>
$script:failed = 0
function Ok($m)   { Write-Host "[ok]   $m" -ForegroundColor Green }
function Warn($m) { Write-Host "[warn] $m" -ForegroundColor Yellow }
function Bad($m)  { Write-Host "[FAIL] $m" -ForegroundColor Red; $script:failed++ }

# 1. Python
$pyOut = (& python --version 2>&1 | Out-String).Trim()
if ($pyOut -match 'Python 3\.(12|13)\.') { Ok "$pyOut" }
elseif ($pyOut) { Bad "$pyOut. This project is pinned to Python 3.12 or 3.13 (see .python-version)." }
else { Bad "python was not found on PATH." }
if ($env:VIRTUAL_ENV) { Ok "virtual environment active: $env:VIRTUAL_ENV" } else { Warn "no virtual environment is active (run .\.venv\Scripts\Activate.ps1)" }

# 2. Dependencies
& python -m pip check *> $null
if ($LASTEXITCODE -eq 0) { Ok "pip check: dependencies are consistent" } else { Bad "pip check reported problems. Run: python -m pip check" }

# 3. .env exists and is ignored by git
if (Test-Path .env) { Ok ".env exists" } else { Bad ".env is missing. Copy .env.example to .env and set the passwords." }
& git check-ignore -q .env 2>$null
if ($LASTEXITCODE -eq 0) { Ok ".env is ignored by git" } else { Bad ".env is NOT ignored by git. Add it to .gitignore before committing." }

# 4. Docker database
if (Get-Command docker -ErrorAction SilentlyContinue) {
  $health = (& docker inspect -f "{{.State.Health.Status}}" contextos-db 2>$null | Out-String).Trim()
  if ($health -eq "healthy") { Ok "Docker database container is healthy" }
  elseif ($health) { Warn "Docker database container status: $health" }
  else { Warn "Docker database container not found. Start it with: docker compose up -d db" }
} else {
  Warn "docker was not found. Install Docker Desktop to get PostgreSQL with pgvector (see README)."
}

# 5. Database connection and pgvector
& python -m scripts.check_pgvector
if ($LASTEXITCODE -eq 0) { Ok "database reachable, pgvector working" } else { Bad "database or pgvector check failed (message above)" }

# 6. Migrations
$cur = (& python -m alembic current 2>&1 | Out-String)
if ($cur -match '\(head\)') { Ok "database schema is at the latest migration" } else { Warn "database is not at the latest migration. Run: python -m alembic upgrade head" }

# 7. Frontend tooling
$nodeV = (& node --version 2>$null | Out-String).Trim()
if ($nodeV -match '^v(2[0-9]|[3-9][0-9])\.') { Ok "node $nodeV" } else { Warn "node 20 or newer is recommended (found: '$nodeV')" }
if (Test-Path frontend\node_modules) { Ok "frontend dependencies installed" } else { Warn "frontend dependencies missing. Run: cd frontend; npm install" }

Write-Host ""
if ($script:failed -eq 0) { Write-Host "Environment looks good." -ForegroundColor Green; exit 0 }
else { Write-Host "$($script:failed) check(s) failed." -ForegroundColor Red; exit 1 }
