<#
    Refresh the "What they're working on" cards: news, tech press, official
    feeds and Reddit, for every company in jobs/news.py's list.

    Meant to be run by a scheduler with nobody watching, so it does three
    things a hand-run command does not:

      * writes a dated log under .run\news\ (kept 30 days), so a quiet day and
        a broken day can be told apart afterwards;
      * refuses to start while another run is still going (a full run is slow
        on purpose - it pauses between Reddit requests);
      * exits non-zero when the job failed, so the scheduler records a failure.

    Usage:
        powershell -NoProfile -ExecutionPolicy Bypass -File scripts\refresh_news.ps1
        ... -File scripts\refresh_news.ps1 -Company "EY"      (one company)

    ASCII only, deliberately: Windows PowerShell 5.1 reads an unsigned .ps1 as
    ANSI unless it carries a BOM.
#>
param(
    [string[]]$Company = @()
)

$ErrorActionPreference = "Stop"
$root    = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "Backend"
$python  = Join-Path $backend ".venv\Scripts\python.exe"
$logDir  = Join-Path $root ".run\news"
$lock    = Join-Path $logDir "running.lock"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$log = Join-Path $logDir ("{0:yyyy-MM-dd_HHmm}.log" -f (Get-Date))

function Write-Log([string]$text) {
    $line = "{0:HH:mm:ss}  {1}" -f (Get-Date), $text
    Add-Content -Path $log -Value $line -Encoding UTF8
    Write-Host $line
}

if (-not (Test-Path $python)) {
    Write-Log "Backend virtualenv not found at $python - run the first-time setup in README.md."
    exit 2
}

# A lock older than 2 hours is a crashed run, not a running one.
if (Test-Path $lock) {
    $age = (Get-Date) - (Get-Item $lock).LastWriteTime
    if ($age.TotalMinutes -lt 120) {
        Write-Log "Another refresh is still running (started $([int]$age.TotalMinutes) min ago). Skipping."
        exit 0
    }
    Write-Log "Removing a stale lock ($([int]$age.TotalMinutes) min old)."
}
Set-Content -Path $lock -Value $PID

$code = 1
try {
    Write-Log "Refresh started."
    $argsList = @("-m", "backend_M15_Company_Guider.jobs.news")
    foreach ($name in $Company) { $argsList += @("--company", $name) }

    $env:PYTHONIOENCODING = "utf-8"
    Push-Location $backend
    try {
        # stderr is merged so a traceback lands in the log, not nowhere.
        & $python @argsList 2>&1 | ForEach-Object { Write-Log "$_" }
        $code = $LASTEXITCODE
    } finally {
        Pop-Location
    }
    if ($code -eq 0) { Write-Log "Refresh finished." } else { Write-Log "Refresh FAILED (exit code $code)." }
} catch {
    Write-Log "Refresh crashed: $($_.Exception.Message)"
    $code = 1
} finally {
    Remove-Item -Path $lock -Force -ErrorAction SilentlyContinue
    # Keep a month of logs.
    Get-ChildItem -Path $logDir -Filter "*.log" |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } |
        Remove-Item -Force -ErrorAction SilentlyContinue
}
exit $code
