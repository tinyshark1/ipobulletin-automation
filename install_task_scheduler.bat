@echo off
echo ============================================================
echo   REGISTERING IPO BULLETIN 24/7 WINDOWS TASK SCHEDULER
echo ============================================================
schtasks /create /tn "IPOBulletin-AutoPublisher" /tr "C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\run_scheduled.bat" /sc HOURLY /mo 1 /f
if %ERRORLEVEL% EQU 0 (
    echo.
    echo [OK] Successfully registered IPOBulletin-AutoPublisher!
    echo It will run automatically every 1 hour in the background.
    echo Logs: logs\scheduler.log
) else (
    echo.
    echo [!] Failed. Please right-click this file and select "Run as Administrator".
)
pause
