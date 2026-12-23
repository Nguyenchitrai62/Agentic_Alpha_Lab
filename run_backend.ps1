# Web backend (127.0.0.1:8724) + Cloudflare tunnel connector (api-crypto.nguyenchitrai.id.vn) + local frontend.
#
#   .\run_backend.ps1              run in THIS terminal: starts frontend (localhost:5500) and tunnel, opens browser,
#                                  streams backend logs here. Ctrl+C stops backend, frontend and tunnel.
#   .\run_backend.ps1 -AccessLog   same, also print every HTTP request
#   .\run_backend.ps1 -Background  run hidden (auto-restart on crash), logs in artifacts\web\backend.log
#   .\run_backend.ps1 -Status      show what is running and check local + frontend + public /health
#   .\run_backend.ps1 -Stop        stop the backend, frontend and tunnel connector
#   .\run_backend.ps1 -NoOpen      do not automatically open the browser
#   .\run_backend.ps1 -NoFrontend  run backend + tunnel only without local frontend
# The tunnel token is read from CLOUDFLARE_TUNNEL_TOKEN in the local .env (gitignored; never commit it).
param([switch]$Background, [switch]$Stop, [switch]$Status, [switch]$AccessLog, [switch]$Ensure, [switch]$NoOpen, [switch]$NoFrontend, [int]$FrontendPort = 0)
# WinPS 5.1 output fix (encoding only): UTF-8 output so Vietnamese diacritics print correctly.
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$root = $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
$logDir = Join-Path $root "artifacts\web"
New-Item -ItemType Directory -Force $logDir | Out-Null
$cfLog = Join-Path $logDir "cloudflared_api.log"
$publicUrl = "https://api-crypto.nguyenchitrai.id.vn/health"
$frontDir = Join-Path $root "frontend"

function Get-EnvValue([string]$name, [string]$default = "") {
    $f = Join-Path $root ".env"
    if (Test-Path $f) {
        $m = Select-String -Path $f -Pattern "^\s*$name\s*=\s*(.*)$" | Select-Object -First 1
        if ($m) { return $m.Matches[0].Groups[1].Value.Trim().Trim('"').Trim("'") }
    }
    return $default
}
$port = [int](Get-EnvValue "WEB_PORT" "8724")
if ($FrontendPort -gt 0) {
    $fePort = $FrontendPort
} else {
    $fePort = [int](Get-EnvValue "FRONTEND_PORT" (Get-EnvValue "WEB_FRONTEND_PORT" "5500"))
}
$feUrl = "http://127.0.0.1:$fePort"

function Get-Procs {
    $all = try { @(Get-CimInstance Win32_Process -ErrorAction Stop) } catch {
        try { @(Get-WmiObject Win32_Process -ErrorAction Stop) } catch { @() }
    }
    [pscustomobject]@{
        Supervisors = @($all | Where-Object { $_.Name -eq "powershell.exe" -and $_.CommandLine -match "start_backend\.ps1" })
        Servers     = @($all | Where-Object { $_.Name -eq "python.exe" -and $_.CommandLine -match ("backend" + "\.server:app") })
        Tunnels     = @($all | Where-Object { $_.Name -eq "cloudflared.exe" -and $_.CommandLine -match "cloudflared_api\.log" })
        Frontends   = @($all | Where-Object { $_.Name -eq "python.exe" -and $_.CommandLine -match "http\.server" -and $_.CommandLine -match "frontend" })
    }
}
function Stop-All {
    $p = Get-Procs
    @($p.Supervisors + $p.Servers + $p.Tunnels + $p.Frontends) | Where-Object { $_ } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
function Test-Url([string]$url, [int]$timeout = 5) {
    try { return (Invoke-WebRequest -UseBasicParsing $url -TimeoutSec $timeout).StatusCode -eq 200 } catch { return $false }
}
function Start-Tunnel {
    $token = Get-EnvValue "CLOUDFLARE_TUNNEL_TOKEN"
    $exe = (Get-Command cloudflared.exe -ErrorAction SilentlyContinue).Source
    if (-not $exe) { $exe = "C:\Program Files (x86)\cloudflared\cloudflared.exe" }
    if (-not $token) { Write-Host "Tunnel: CLOUDFLARE_TUNNEL_TOKEN is not set in .env - skipped (local only)." -ForegroundColor Yellow; return $null }
    if (-not (Test-Path $exe)) { Write-Host "Tunnel: cloudflared.exe not found - skipped." -ForegroundColor Yellow; return $null }
    Write-Host "Tunnel: connecting api-crypto.nguyenchitrai.id.vn -> 127.0.0.1:$port (log: artifacts\web\cloudflared_api.log)"
    return Start-Process $exe -WindowStyle Hidden -PassThru -ArgumentList "tunnel", "--no-autoupdate", "--logfile", $cfLog, "run", "--token", $token
}
function Start-Frontend {
    if ($NoFrontend) { return $null }
    $p = Get-Procs
    $proc = $null
    if ($p.Frontends.Count -eq 0) {
        Write-Host "Frontend: khởi động local server tại $feUrl ..."
        $proc = Start-Process $py -WindowStyle Hidden -WorkingDirectory $root -PassThru `
            -ArgumentList "-m", "http.server", "$fePort", "--bind", "127.0.0.1", "--directory", $frontDir
    } else {
        Write-Host "Frontend: đang chạy tại $feUrl"
    }
    $ok = $false
    for ($i = 0; $i -lt 15 -and -not $ok; $i++) {
        Start-Sleep -Milliseconds 400
        $ok = Test-Url "$feUrl/" 2
    }
    if ($ok) {
        Write-Host "Frontend: $feUrl (local admin, không cần đăng nhập)" -ForegroundColor Cyan
    } else {
        Write-Host "Frontend: chưa phản hồi trên $feUrl" -ForegroundColor Yellow
    }
    return $proc
}

if ($Stop) { Stop-All; Write-Host "Stopped backend, frontend and tunnel connector."; return }

if ($Status) {
    $p = Get-Procs
    Write-Host ("Backend processes: {0} (background supervisor: {1}) | tunnel connectors: {2} | frontend: {3}" -f $p.Servers.Count, $p.Supervisors.Count, $p.Tunnels.Count, $p.Frontends.Count)
    try { $h = Invoke-RestMethod "http://127.0.0.1:$port/health" -TimeoutSec 5; Write-Host ("Local backend: {0} (http://127.0.0.1:{1})" -f $h.status, $port) }
    catch { Write-Host "Local backend http://127.0.0.1:$port/health : NOT RESPONDING" -ForegroundColor Red }
    $feOk = Test-Url "$feUrl/" 3
    Write-Host ("Local frontend {0} : {1}" -f $feUrl, $(if ($feOk) { "OK" } else { "NOT RESPONDING" }))
    Write-Host ("Public {0} : {1}" -f $publicUrl, $(if (Test-Url $publicUrl 15) { "OK" } else { "NOT REACHABLE" }))
    return
}

if ($Ensure) {
    $ensureLog = Join-Path $logDir "watchdog.log"
    $healthy = $false
    try {
        $h = Invoke-RestMethod "http://127.0.0.1:$port/health" -TimeoutSec 10
        $healthy = $h.status -eq "ok" # BE returns 503 if the scheduler heartbeat is stale (>40 minutes).
    } catch { $healthy = $false }
    if (-not $healthy) {
        Add-Content $ensureLog ("{0}  backend down or scheduler stale -> restarting" -f (Get-Date -Format s))
        $Background = $true
    } elseif ((Get-Procs).Tunnels.Count -eq 0) {
        Add-Content $ensureLog ("{0}  tunnel connector missing -> starting it" -f (Get-Date -Format s))
        Start-Tunnel | Out-Null
        return
    } else { return }
}

if ($Background) {
    Stop-All
    $beLog = Join-Path $logDir "backend.log"
    $logStart = if (Test-Path $beLog) { (Get-Item $beLog).Length } else { 0 }
    Start-Process powershell.exe -WindowStyle Hidden -WorkingDirectory $root `
        -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $root "deploy\start_backend.ps1")
    Start-Tunnel | Out-Null
    Start-Frontend | Out-Null
    $ok = $false; for ($i = 0; $i -lt 20 -and -not $ok; $i++) { Start-Sleep -Seconds 2; $ok = Test-Url "http://127.0.0.1:$port/health" }
    Write-Host ("Backend (background): {0}. Logs: artifacts\web\backend.log. Stop with .\run_backend.ps1 -Stop" -f $(if ($ok) { "OK" } else { "NOT RESPONDING" }))
    if ($ok -and (-not $NoOpen) -and (-not $NoFrontend)) {
        Start-Process $feUrl
    }
    # The startup check runs at once inside the backend: show its report (missing / repaired / still to catch up) here.
    $shown = $false
    for ($i = 0; $i -lt 45 -and $ok -and -not $shown; $i++) {
        Start-Sleep -Seconds 2
        $fs = [System.IO.File]::Open($beLog, "Open", "Read", "ReadWrite")
        try { [void]$fs.Seek($logStart, "Begin"); $new = (New-Object System.IO.StreamReader($fs)).ReadToEnd() } finally { $fs.Close() }
        $lines = @($new -split "`r?`n")
        $b = -1; $e = -1
        for ($j = 0; $j -lt $lines.Count; $j++) {
            if ($b -lt 0 -and $lines[$j] -match "=== STARTUP CHECK ===") { $b = $j }
            elseif ($b -ge 0 -and $lines[$j] -match "=== END STARTUP CHECK ===") { $e = $j; break }
        }
        if ($e -gt $b -and $b -ge 0) {
            $lines[$b..$e] | ForEach-Object { Write-Host ($_ -replace '^\S+ \S+\s+INFO\s+', '') }
            $shown = $true
        }
    }
    if ($ok -and -not $shown) { Write-Host "Startup check still running - see artifacts\web\backend.log" -ForegroundColor Yellow }
    Write-Host "Theo doi chay bu: Get-Content artifacts\web\backend.log -Wait -Tail 20  (cac dong 'cycle step')"
    return
}

# ---------------- foreground (default)
Stop-All   # one instance only: replaces a background or older run
Set-Location $root
$env:PYTHONUTF8 = "1"
$tunnel = Start-Tunnel
$feProc = Start-Frontend
if ((-not $NoOpen) -and (-not $NoFrontend)) {
    Start-Job -ScriptBlock {
        param($healthUrl, $targetUrl)
        $ready = $false
        for ($i = 0; $i -lt 30 -and -not $ready; $i++) {
            Start-Sleep -Milliseconds 500
            try { $ready = (Invoke-WebRequest -UseBasicParsing $healthUrl -TimeoutSec 2).StatusCode -eq 200 } catch { $ready = $false }
        }
        if ($ready) { Start-Process $targetUrl }
    } -ArgumentList "http://127.0.0.1:$port/health", $feUrl | Out-Null
}
Write-Host "Backend: http://127.0.0.1:$port  (Ctrl+C to stop backend + frontend + tunnel)" -ForegroundColor Green
$uv = @("-m", "uvicorn", "backend.server:app", "--host", "127.0.0.1", "--port", "$port", "--timeout-keep-alive", "30")
if (-not $AccessLog) { $uv += "--no-access-log" }
try {
    & $py @uv
}
finally {
    if ($feProc) { Stop-Process -Id $feProc.Id -Force -ErrorAction SilentlyContinue }
    if ($tunnel) { Stop-Process -Id $tunnel.Id -Force -ErrorAction SilentlyContinue }
    (Get-Procs).Frontends | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Write-Host "Backend, frontend and tunnel stopped." -ForegroundColor Yellow
}
