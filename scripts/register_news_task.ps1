<#
    Put the news refresh on a daily schedule in Windows Task Scheduler.

        powershell -NoProfile -ExecutionPolicy Bypass -File scripts\register_news_task.ps1
        ... -File scripts\register_news_task.ps1 -At 06:30
        ... -File scripts\register_news_task.ps1 -Remove        (take it off again)

    What it sets up:
      * once a day at -At (default 07:30), running scripts\refresh_news.ps1;
      * runs as YOU, only while you are logged on - no password is stored;
      * if the PC was off or asleep at that time, it runs as soon as the PC is
        back (StartWhenAvailable), so a missed morning is caught up, not lost;
      * never two at once, and gives up after 2 hours;
      * does not need a battery check: it runs on battery too.

    Nothing here touches the database or the code; it only creates, or removes,
    one scheduled task named "M15 Company Guider - news refresh".

    ASCII only, deliberately (Windows PowerShell 5.1 reads unsigned scripts as ANSI).
#>
param(
    [string]$At = "07:30",
    [switch]$Remove
)

$ErrorActionPreference = "Stop"
$name   = "M15 Company Guider - news refresh"
$script = Join-Path $PSScriptRoot "refresh_news.ps1"

if ($Remove) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
        Write-Host "Removed: $name"
    } else {
        Write-Host "Nothing to remove: '$name' is not registered."
    }
    exit 0
}

if (-not (Test-Path $script)) { throw "Cannot find $script" }

$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`"" `
    -WorkingDirectory (Split-Path -Parent $PSScriptRoot)
$trigger  = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2)
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger `
    -Settings $settings -Principal $principal `
    -Description "Refreshes the Company Guider 'What they're working on' cards. Logs: Company_Guider\.run\news" `
    -Force | Out-Null

$task = Get-ScheduledTask -TaskName $name
Write-Host "Registered: $name"
Write-Host ("Runs daily at {0}; next run: {1}" -f $At, (Get-ScheduledTaskInfo -TaskName $name).NextRunTime)
Write-Host "Logs: $(Join-Path (Split-Path -Parent $PSScriptRoot) '.run\news')"
Write-Host "Run it now to test: Start-ScheduledTask -TaskName '$name'"
