# Tests for process.ps1. Exits 1 if any case fails. ASCII only.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'process.ps1')

$failed = 0
function Assert-That {
    param([string] $Name, [bool] $Actual, [bool] $Expected)
    if ($Actual -eq $Expected) { Write-Host "ok    $Name" }
    else { Write-Host "FAIL  $Name (got $Actual)"; $script:failed++ }
}
function Test-Line {
    param([string] $Line, [string] $Id = 'm15-api', [string] $RunDir = 'C:\repo\.run')
    Test-PaneCommandLine -CommandLine $Line -Id $Id -RunDir $RunDir
}

$head = 'powershell -NoProfile -ExecutionPolicy Bypass -File'
$own = "$head C:\repo\scripts\pane.ps1 -Id m15-api -RunDir C:\repo\.run"

Assert-That 'own pane' (Test-Line $own) $true
Assert-That 'case does not matter' (Test-Line $own.ToUpper()) $true
Assert-That 'sibling repo pane' (Test-Line "$head C:\other\scripts\pane.ps1 -Id m15-api -RunDir C:\repo\.run") $true
Assert-That 'quoted run dir with spaces' (Test-Line "$head `"C:\my repo\scripts\pane.ps1`" -Id m15-api -RunDir `"C:\my repo\.run`"" -RunDir 'C:\my repo\.run') $true
Assert-That 'another id' (Test-Line $own -Id 'm01-api') $false
Assert-That 'id that prefixes the pane id' (Test-Line $own -Id 'm15') $false
Assert-That 'id that extends the pane id' (Test-Line "$head C:\repo\scripts\pane.ps1 -Id m15 -RunDir C:\repo\.run") $false
Assert-That 'another run dir' (Test-Line $own -RunDir 'C:\else\.run') $false
Assert-That 'run dir that prefixes the pane run dir' (Test-Line "$own-old") $false
Assert-That 'mentions pane.ps1 only' (Test-Line 'notepad C:\repo\scripts\pane.ps1') $false
Assert-That 'empty command line' (Test-Line '') $false
Assert-That 'pid 0' (Test-PaneAlive -ProcessId 0 -Id 'm15-api' -RunDir 'C:\repo\.run') $false
Assert-That 'unrelated live process' (Test-PaneAlive -ProcessId $PID -Id 'm15-api' -RunDir 'C:\repo\.run') $false

# A real process started the way Start-Pane starts one.
$temp = Join-Path ([IO.Path]::GetTempPath()) ("pane-test-" + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $temp
$fake = Join-Path $temp 'pane.ps1'
Set-Content -Path $fake -Value 'param($Id, $RunDir) Start-Sleep -Seconds 30' -Encoding ascii
$child = Start-Process powershell -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $fake, '-Id', 'm15-api', '-RunDir', $temp -PassThru -WindowStyle Hidden
try {
    Assert-That 'a live pane' (Test-PaneAlive -ProcessId $child.Id -Id 'm15-api' -RunDir $temp) $true
}
finally {
    Stop-Process -Id $child.Id -Force -ErrorAction SilentlyContinue
    $null = $child.WaitForExit(5000)
    Remove-Item -Path $temp -Recurse -Force -ErrorAction SilentlyContinue
}

if ($failed) { Write-Host "$failed failed"; exit 1 }
Write-Host 'all passed'
