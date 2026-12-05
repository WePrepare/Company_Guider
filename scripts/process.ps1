# Is a recorded PID still one of our panes? The only place that decides.
# Dot-sourced by launch.ps1 and control.ps1. ASCII only.
#
# Alive is not enough: Windows reuses PIDs. A .pid file left from an earlier
# day can name an unrelated program, which the launcher would then report as
# "already running" and a stop would kill. A pane is ours only if it runs a
# pane.ps1 with this service id and this .run directory. The pane.ps1 may be a
# sibling repo's: its tabs report into the launching repo's .run directory.

function Test-PaneCommandLine {
    param([string] $CommandLine, [string] $Id, [string] $RunDir)
    if (-not $CommandLine -or -not $Id -or -not $RunDir) { return $false }
    $name = [regex]::Escape($Id)
    $dir = [regex]::Escape($RunDir.TrimEnd('\'))
    # -match ignores case. (?=\s|$) stops "m15" from matching "m15-api".
    return ($CommandLine -match '[\\/\s"]pane\.ps1"?\s') -and
        ($CommandLine -match "\s-Id\s+`"?$name`"?(?=\s|`$)") -and
        ($CommandLine -match "\s-RunDir\s+`"?$dir\\?`"?(?=\s|`$)")
}

function Test-PaneAlive {
    param([int] $ProcessId, [string] $Id, [string] $RunDir)
    if (-not $ProcessId) { return $false }
    try { $found = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction Stop }
    catch { return $false }
    if (-not $found) { return $false }
    return Test-PaneCommandLine -CommandLine $found.CommandLine -Id $Id -RunDir $RunDir
}
