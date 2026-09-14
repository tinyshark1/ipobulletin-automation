# ==============================================================================
# IPO Bulletin Automation - Windows Task Scheduler Setup
# ==============================================================================
param (
    [int]$IntervalHours = 1
)

$TaskName = "IPOBulletin-AutoPublisher"
$BatchFile = Join-Path $PSScriptRoot "run_scheduled.bat"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  IPO BULLETIN - WINDOWS TASK SCHEDULER INSTALLER" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

if (-not (Test-Path $BatchFile)) {
    Write-Host "[!] Error: $BatchFile does not exist." -ForegroundColor Red
    exit 1
}

Write-Host "`nRegistering Windows Scheduled Task: $TaskName" -ForegroundColor Yellow
Write-Host "Frequency: Every $IntervalHours hour(s)" -ForegroundColor White
Write-Host "Target: $BatchFile" -ForegroundColor White

# Register using schtasks
$cmd = "schtasks /create /tn `"$TaskName`" /tr `"`"$BatchFile`"`" /sc HOURLY /mo $IntervalHours /f"
Invoke-Expression $cmd

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n[✓] SUCCESS: Scheduled task '$TaskName' registered successfully!" -ForegroundColor Green
    Write-Host "The pipeline will run automatically every $IntervalHours hour(s) in the background." -ForegroundColor White
    Write-Host "Execution logs will be saved to: logs\scheduler.log`n" -ForegroundColor Gray
    Write-Host "To check task status anytime, run:" -ForegroundColor Yellow
    Write-Host "    schtasks /query /tn `"$TaskName`" /v /fo list" -ForegroundColor White
    Write-Host "To remove the task anytime, run:" -ForegroundColor Yellow
    Write-Host "    .\uninstall_task_scheduler.ps1`n" -ForegroundColor White
} else {
    Write-Host "`n[!] Failed to register scheduled task. Please run PowerShell as Administrator and try again." -ForegroundColor Red
}
