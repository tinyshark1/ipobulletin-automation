# Open WebUI Upgrade and Backup Guide

## 1. Automated Backups
A dated backup of `webui.db` is performed using SQLite's online backup API:
```powershell
python "C:\Users\Raj K Verma\ai-workspace\backup_webui.py"
```
- Backups are stored in `C:\Users\Raj K Verma\ai-workspace\backups\webui_YYYYMMDD_HHMMSS.db`.
- The script automatically maintains the 7 most recent backups and prunes older ones.

## 2. Configuration Versioning & Restore
All tools, skills, prompts, model presets, and configuration keys are exported as individual JSON files in:
`C:\Users\Raj K Verma\ai-workspace\owui-config\`

To re-export the latest configuration at any time:
```powershell
python "C:\Users\Raj K Verma\ai-workspace\export_config.py"
```

To restore configuration from versioned JSON files:
```powershell
# Dry run first to verify
python "C:\Users\Raj K Verma\ai-workspace\restore_config.py" --dry-run

# Execute restore
python "C:\Users\Raj K Verma\ai-workspace\restore_config.py"
```

## 3. Safe Upgrade Procedure (Non-Launcher)
The portable Electron launcher often aborts when downloading heavy HuggingFace models.
Follow this standard non-launcher upgrade procedure:

### Step 1: Back up the database
```powershell
python "C:\Users\Raj K Verma\ai-workspace\backup_webui.py"
```

### Step 2: Stop Open WebUI
```powershell
Get-Process | Where-Object { $_.CommandLine -like "*open-webui.exe*" } | Stop-Process -Force
```

### Step 3: Upgrade Open WebUI package via embedded Python
```powershell
& "C:\Users\Raj K Verma\AppData\Roaming\open-webui\python\python.exe" -m pip install --upgrade open-webui
```

### Step 4: Verify and restart Open WebUI
```powershell
& "C:\Users\Raj K Verma\AppData\Roaming\open-webui\start-owui.cmd"
```
Or run the master launcher:
```powershell
cmd.exe /c "C:\Users\Raj K Verma\start-ai-stack.cmd"
```
