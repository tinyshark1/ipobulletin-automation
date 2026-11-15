@echo off
REM Start the full local AI stack: Ollama (11434), router (3001), tool server (8000), Open WebUI (8080)
REM Safe to re-run: each service checks its port first.
REM Hardened wrapper calls: no fragile inline quoting.

echo [0/4] Checking Ollama :11434...
curl.exe -s -o nul --max-time 3 http://127.0.0.1:11434/api/tags
if errorlevel 1 (
  echo    Starting Ollama...
  start "ollama" /min cmd /c ""C:\Users\Raj K Verma\start-ollama.cmd""
  timeout /t 4 /nobreak > nul
) else (
  echo    Already running (HTTP 200)
)

echo [1/4] Checking FreeLLMAPI router :3001...
curl.exe -s -o nul --max-time 3 http://127.0.0.1:3001/api/health
if errorlevel 1 (
  echo    Starting FreeLLMAPI router...
  start "fla-router" /min cmd /c ""C:\Users\Raj K Verma\freellmapi\start-router.cmd""
  timeout /t 5 /nobreak > nul
) else (
  echo    Already running (HTTP 200/401 responding)
)

echo [2/4] Checking Tool server :8000...
curl.exe -s -o nul --max-time 3 http://127.0.0.1:8000/health
if errorlevel 1 (
  echo    Starting Tool server...
  start "tools" /min cmd /c ""C:\Users\Raj K Verma\ai-workspace\start-tools.cmd""
  timeout /t 4 /nobreak > nul
) else (
  echo    Already running (HTTP 200)
)

echo [3/4] Checking Open WebUI :8080...
curl.exe -s -o nul --max-time 3 http://127.0.0.1:8080/
if errorlevel 1 (
  echo    Starting Open WebUI...
  start "open-webui" /min cmd /c ""C:\Users\Raj K Verma\AppData\Roaming\open-webui\start-owui.cmd""
  timeout /t 5 /nobreak > nul
) else (
  echo    Already running (HTTP 200)
)

echo.
echo ========================================================
echo Local AI Stack Status:
echo   Open WebUI  : http://127.0.0.1:8080
echo   Router      : http://127.0.0.1:3001
echo   Tool server : http://127.0.0.1:8000/health (docs at /docs)
echo   Ollama      : http://127.0.0.1:11434
echo ========================================================
