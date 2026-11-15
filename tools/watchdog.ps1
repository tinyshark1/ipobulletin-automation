# AI Stack Health Watchdog Loop
# Monitors local ports 11434 (Ollama), 3001 (Router), 8000 (Tool Server), 8080 (Open WebUI)
# If a service is down, restarts it and logs to watchdog.log.

$ErrorActionPreference = 'SilentlyContinue'
$logFile = 'C:\Users\Raj K Verma\ai-workspace\watchdog.log'

function Log-Message($msg) {
    $ts = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
    $line = "[$ts] $msg"
    Add-Content -Path $logFile -Value $line
}

$services = @(
    @{
        Name    = 'Ollama'
        Url     = 'http://127.0.0.1:11434/api/tags'
        Command = 'C:\Users\Raj K Verma\start-ollama.cmd'
    },
    @{
        Name    = 'Router'
        Url     = 'http://127.0.0.1:3001/api/health'
        Command = 'C:\Users\Raj K Verma\freellmapi\start-router.cmd'
    },
    @{
        Name    = 'ToolServer'
        Url     = 'http://127.0.0.1:8000/health'
        Command = 'C:\Users\Raj K Verma\ai-workspace\start-tools.cmd'
    },
    @{
        Name    = 'OpenWebUI'
        Url     = 'http://127.0.0.1:8080/'
        Command = 'C:\Users\Raj K Verma\AppData\Roaming\open-webui\start-owui.cmd'
    }
)

Log-Message "Watchdog service started. Monitoring AI stack..."

$failCounts = @{}
foreach ($s in $services) { $failCounts[$s.Name] = 0 }

while ($true) {
    foreach ($s in $services) {
        $name = $s.Name
        $url = $s.Url
        $cmd = $s.Command

        $alive = $false
        try {
            $code = (curl.exe -s -o nul -w "%{http_code}" --max-time 4 $url)
            if ($code -match '^(200|302|401|404)$') {
                $alive = $true
            }
        } catch {
            $alive = $false
        }

        if ($alive) {
            $failCounts[$name] = 0
        } else {
            $failCounts[$name]++
            Log-Message "WARNING: Service $name is not responding (consecutive fails: $($failCounts[$name]))"

            # If failed twice (~60 seconds down), trigger restart
            if ($failCounts[$name] -ge 2) {
                Log-Message "RESTARTING: Service $name via $cmd"
                try {
                    Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = "cmd.exe /c `"$cmd`"" } | Out-Null
                    Log-Message "RESTARTED: Service $name spawned successfully."
                } catch {
                    Log-Message "ERROR: Failed to spawn $cmd - $_"
                }
                $failCounts[$name] = 0
                Start-Sleep -Seconds 10
            }
        }
    }

    Start-Sleep -Seconds 30
}
