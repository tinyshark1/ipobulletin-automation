# ==============================================================================
# IPO Bulletin Automation - Windows Task Scheduler Uninstaller
# ==============================================================================
$TaskName = "IPOBulletin-AutoPublisher"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  IPO BULLETIN - WINDOWS TASK SCHEDULER UNINSTALLER" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

Write-Host "`nRemoving Windows Scheduled Task: $TaskName" -ForegroundColor Yellow

$cmd = "schtasks /delete /tn `"$TaskName`" /f"
Invoke-Expression $cmd

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n[✓] Scheduled task '$TaskName' removed successfully." -ForegroundColor Green
} else {
    Write-Host "`n[!] Failed to delete task (it may not exist or requires Administrator permissions)." -ForegroundColor Red
}
