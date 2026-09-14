@echo off
setlocal
cd /d "C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation"
set PYTHONIOENCODING=utf-8

echo ============================================================ >> logs\scheduler.log
echo Run started at %DATE% %TIME% >> logs\scheduler.log
echo ============================================================ >> logs\scheduler.log

"C:\Users\Raj K Verma\AppData\Local\Programs\Python\Python312\python.exe" -u run_pipeline.py >> logs\scheduler.log 2>&1

echo Run completed with exit code %ERRORLEVEL% at %DATE% %TIME% >> logs\scheduler.log
echo. >> logs\scheduler.log
endlocal
