$id = (Get-Content -LiteralPath 'C:\strehl-scratch\impl\qf-restack\live\session6\ready.json' -Raw | ConvertFrom-Json).pid
$p = Get-Process -Id $id -ErrorAction SilentlyContinue
if (-not $p) { "desktop $id already gone"; exit 0 }
"closing desktop $id by its window: " + $p.CloseMainWindow()
$t = 0
while ((Get-Process -Id $id -ErrorAction SilentlyContinue) -and $t -lt 120) { Start-Sleep -Seconds 1; $t++ }
if (Get-Process -Id $id -ErrorAction SilentlyContinue) { "desktop $id still running after $t s" } else { "desktop $id exited after $t s" }
Get-Process | Where-Object { $_.ProcessName -match '^strehl' } | ForEach-Object { "$($_.Id) $($_.ProcessName) " + $(if ((Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine -match 'capture-receiver') {'receiver'} else {'OTHER'}) }
