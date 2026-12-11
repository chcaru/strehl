# Put the installed desktop and receiver back to the copy kept before the acceptance session's update.
#   pwsh -File desktop-rollback.ps1 [-Backup <folder>] [-DryRun]
# Stops the receiver (by its executable path and its --capture-receiver config, as "Stop receiver.ps1" does,
# never an interactive window), mirrors the backup over %LOCALAPPDATA%\Programs\Strehl, puts back
# strehl-raw-archive.exe from the backup's copy if one was kept, starts the receiver with
# "Start receiver automatically.ps1" and checks that the receiver answers on its port.
param(
    [string]$Backup = "$env:LOCALAPPDATA\Programs\Strehl-backup-20261211-pre-acceptance",
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$install = "$env:LOCALAPPDATA\Programs\Strehl"
$recv = "$env:LOCALAPPDATA\StrehlCaptureReceiver"
if (!(Test-Path -LiteralPath (Join-Path $Backup 'Strehl.exe'))) { throw "No backup at $Backup" }
$config = Join-Path $recv 'receiver.json'
$exe = Join-Path $install 'Strehl.exe'
$targets = Get-CimInstance Win32_Process -Filter "Name='Strehl.exe'" | Where-Object {
    $_.ExecutablePath -eq $exe -and $_.CommandLine.Contains('--capture-receiver') -and $_.CommandLine.Contains($config)
}
"receiver processes to stop: $(@($targets).ProcessId -join ', ')"
$others = Get-CimInstance Win32_Process -Filter "Name='Strehl.exe'" | Where-Object { $_.ExecutablePath -eq $exe -and -not $_.CommandLine.Contains('--capture-receiver') }
if ($others) { throw "An interactive Strehl window runs from the install ($(@($others).ProcessId -join ', ')): not touched; stop here." }
if ($DryRun) { "would stop them, mirror $Backup -> $install, restore strehl-raw-archive.exe if kept, start the receiver"; return }
$targets | ForEach-Object { Stop-Process -Id $_.ProcessId -Confirm:$false }
Start-Sleep 2
robocopy $Backup $install /MIR /NFL /NDL /NJH /NP | Out-Host
if ($LASTEXITCODE -ge 8) { throw "robocopy failed: $LASTEXITCODE" }
$arch = "$Backup-strehl-raw-archive.exe"   # kept beside the backup, not in it (/MIR would copy it in)
if (Test-Path -LiteralPath $arch) {
    Copy-Item -LiteralPath $arch -Destination (Join-Path $recv 'strehl-raw-archive.exe') -Force
}
& pwsh -NoProfile -File (Join-Path $recv 'Start receiver automatically.ps1')
Start-Sleep 3
$port = ([string](Get-Content -LiteralPath $config -Raw | ConvertFrom-Json).bind).Split(':')[-1]
$ok = (Test-NetConnection 127.0.0.1 -Port $port -WarningAction SilentlyContinue).TcpTestSucceeded
"receiver port $port answering: $ok"
(Get-Content -LiteralPath (Join-Path $install 'desktop-package.json') -Raw | ConvertFrom-Json).build_id
