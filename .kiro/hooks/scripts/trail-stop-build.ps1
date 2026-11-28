# Stop: keep the Trail map in sync after edits. Silent, never fails.
# Builds in the background; skips if a build started in the last 15 minutes may still run.
$ErrorActionPreference = 'SilentlyContinue'
if (-not (Get-Command trail -ErrorAction SilentlyContinue)) { exit 0 }
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$lock = Join-Path $env:TEMP 'celshorts-trail.lock'
if ((Test-Path $lock) -and (((Get-Date) - (Get-Item $lock).LastWriteTime).TotalMinutes -lt 15)) { exit 0 }
New-Item -Path $lock -ItemType File -Force | Out-Null
$cmd = "Set-Location -LiteralPath '$root'; try { trail build --dir .trail/cache *> `$null } finally { Remove-Item -LiteralPath '$lock' -Force }"
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', $cmd
exit 0
