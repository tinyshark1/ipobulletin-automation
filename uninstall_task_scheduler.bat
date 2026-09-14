@echo off
echo ============================================================
echo   REMOVING IPO BULLETIN WINDOWS TASK SCHEDULER
echo ============================================================
schtasks /delete /tn "IPOBulletin-AutoPublisher" /f
if %ERRORLEVEL% EQU 0 (
    echo.
    echo [OK] Successfully removed scheduled task IPOBulletin-AutoPublisher.
) else (
    echo.
    echo [!] Could not remove task.
)
pause
