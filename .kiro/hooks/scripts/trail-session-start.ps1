# SessionStart: refresh the Trail map in the background, print a short ASCII status. Never fails.
$ErrorActionPreference = 'SilentlyContinue'
if (-not (Get-Command trail -ErrorAction SilentlyContinue)) { exit 0 }
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$lock = Join-Path $env:TEMP 'celshorts-trail.lock'
$busy = (Test-Path $lock) -and (((Get-Date) - (Get-Item $lock).LastWriteTime).TotalMinutes -lt 15)
if (-not $busy) {
    New-Item -Path $lock -ItemType File -Force | Out-Null
    $cmd = "Set-Location -LiteralPath '$root'; try { trail build --dir .trail/cache *> `$null } finally { Remove-Item -LiteralPath '$lock' -Force }"
    Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', $cmd
}
Set-Location -LiteralPath $root
$out = trail status --dir .trail/cache 2>&1 | Select-Object -First 4 | ForEach-Object { ($_ -replace '[^\x20-\x7E]+', ' ').Trim() }
"Trail map is refreshing in the background. Use trail ask/callers/skeleton/grep before grepping files."
$out
exit 0
