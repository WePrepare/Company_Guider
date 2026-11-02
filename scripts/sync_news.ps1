<#
    Bring the cards the cloud job made into THIS laptop's database.

        powershell -NoProfile -ExecutionPolicy Bypass -File scripts\sync_news.ps1

    The GitHub Actions job (.github\workflows\news.yml) collects the news every
    day, even while this PC is off, and saves the finished cards as one file on
    a branch called `news-data`. This script fetches that file and loads it
    into the local database. Run it any time - it only adds cards it has not
    seen, so running it twice, or after a week off, is safe.

    It never stops anything from starting: no network, no branch yet, or an
    import error all end in a message and exit code 0.

    ASCII only, deliberately (Windows PowerShell 5.1 reads unsigned scripts as ANSI).
#>
$ErrorActionPreference = "Continue"
$root    = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "Backend"
$python  = Join-Path $backend ".venv\Scripts\python.exe"
$dir     = Join-Path $root ".run\news"
$file    = Join-Path $dir "company_news.json"
New-Item -ItemType Directory -Force -Path $dir | Out-Null

if (-not (Test-Path $python)) { Write-Host "news sync: backend virtualenv missing, skipping."; exit 0 }

Push-Location $root
try {
    git fetch origin news-data --quiet 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "news sync: could not fetch 'news-data' (offline, or the cloud job has not run yet). Skipping."
        exit 0
    }
    # cmd's redirect keeps the bytes as they are; PowerShell's would re-encode them.
    cmd /c "git show origin/news-data:company_news.json > `"$file`"" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $file) -or (Get-Item $file).Length -eq 0) {
        Write-Host "news sync: 'news-data' has no company_news.json yet. Skipping."
        exit 0
    }
} finally {
    Pop-Location
}

$env:PYTHONIOENCODING = "utf-8"
Push-Location $backend
try {
    & $python -m backend_M15_Company_Guider.jobs.news --import $file
    if ($LASTEXITCODE -ne 0) { Write-Host "news sync: import failed (exit code $LASTEXITCODE)." }
} finally {
    Pop-Location
}
exit 0
