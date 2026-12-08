# Rule 51 timing of STREHL_HIGHLIGHT_ROW_TERM=refused against off: two ladder subjects, GPU fold
# and CPU fold (STREHL_GPU_FOLD=off), STREHL_FOLD_TRACE=1, the same build, arms interleaved.
# Holds C:\strehl-scratch\sw\locks\host-quiet.lock (which implies render.lock) for the whole run;
# refuses to start while any lock is held, another build or render runs, or Wow.exe runs.
#   pwsh timing.ps1
$locks = 'C:\strehl-scratch\sw\locks'
$quiet = "$locks\host-quiet.lock"
$out = 'C:\strehl-scratch\sw\a23\timing'
New-Item -ItemType Directory -Force $out | Out-Null

function Get-Busy {
    $own = $PID
    $p = Get-CimInstance Win32_Process | Where-Object {
        ($_.Name -in 'cargo.exe', 'rustc.exe', 'link.exe', 'Wow.exe') -or
        ($_.Name -like 'strehl*' -and $_.ExecutablePath -notlike '*\AppData\Local\Programs\Strehl\*')
    }
    $p | ForEach-Object { "$($_.ProcessId) $($_.Name)" }
}

if (Get-ChildItem $locks -Filter *.lock) { Write-Output "a lock is held: $((Get-ChildItem $locks -Filter *.lock).Name)"; exit 2 }
$busy = Get-Busy
if ($busy) { Write-Output "busy: $busy"; exit 3 }
try {
    $f = [System.IO.File]::Open($quiet, 'CreateNew', 'Write')
    $b = [System.Text.Encoding]::UTF8.GetBytes("a23 $(Get-Date -Format s) rule-51 timing, at most 30 min`n")
    $f.Write($b, 0, $b.Length); $f.Close()
} catch { Write-Output 'host-quiet.lock taken meanwhile'; exit 4 }
# A slot the root reserved for this lane is used now.
if ((Get-Content "$locks\next-slot.txt" -ErrorAction SilentlyContinue) -match 'a23') {
    Remove-Item -Force "$locks\next-slot.txt"
}
Write-Output "host-quiet.lock taken $(Get-Date -Format s)"
try {
    $start = Get-Date
    $runs = @(
        @('bf56', 'D:\StrehlCaptures\stack-1796590004308-2293'),
        @('gg', 'D:\StrehlCaptures\stack-1796555766941-2293')
    )
    foreach ($fold in 'gpu', 'cpu') {
        foreach ($r in $runs) {
            # GPU fold: off, refused, refused, off; CPU fold (slower): off, refused.
            $order = if ($fold -eq 'gpu') { @('off', 'refused', 'refused', 'off') } else { @('off', 'refused') }
            foreach ($arm in $order) {
                if ((Get-Date) -gt $start.AddMinutes(27)) { Write-Output 'stopping: 27 minutes'; break }
                $n = (Get-ChildItem $out -Directory -Filter "t-$fold-$($r[0])-$arm-*" -ErrorAction SilentlyContinue).Count + 1
                $tag = "t-$fold-$($r[0])-$arm-$n"
                $load = (Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 2).CounterSamples | Select-Object -Last 1
                $free = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
                $busy = Get-Busy
                $sw = @("STREHL_HIGHLIGHT_ROW_TERM=$arm", 'STREHL_FOLD_TRACE=1')
                if ($fold -eq 'cpu') { $sw += 'STREHL_GPU_FOLD=off' }
                $line = python "$PSScriptRoot\render.py" "../timing/$tag" $r[1] @sw 2>&1
                Write-Output ("$line | cpu before {0:N1} % | free {1} GB | others: {2}" -f $load.CookedValue, $free, ($busy -join ','))
            }
        }
    }
} finally {
    Remove-Item -Force $quiet -ErrorAction SilentlyContinue
    Write-Output "released $(Get-Date -Format s)"
}
