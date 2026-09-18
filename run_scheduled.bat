@echo off
cd /d "C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation"
set PYTHONIOENCODING=utf-8
"C:\Users\Raj K Verma\AppData\Local\Programs\Python\Python312\python.exe" run_pipeline.py >> "logs\scheduled_runs.log" 2>&1
