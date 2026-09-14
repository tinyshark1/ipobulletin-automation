@echo off
setlocal
echo ============================================================
echo   IPO BULLETIN - LINK TO GITHUB FOR 24/7 CLOUD PUBLISHING
echo ============================================================
echo.
set /p REPO_URL="Enter your GitHub repo URL (e.g. https://github.com/your-username/ipobulletin-automation.git): "
if "%REPO_URL%"=="" (
    echo [!] Repository URL cannot be empty.
    pause
    exit /b 1
)

echo.
echo [*] Setting remote origin...
git remote remove origin 2>nul
git remote add origin %REPO_URL%
git branch -M main

echo [*] Pushing code to GitHub...
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================
    echo [SUCCESS] Code pushed to GitHub successfully!
    echo ============================================================
) else (
    echo.
    echo [!] Push encountered an error. Please verify your repository URL and login.
)

pause
