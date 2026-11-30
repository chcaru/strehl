param([string]$Threads = '32')
# CPU seconds per extra assembly repetition at a given pool size (difference of 6 reps and 1).
$g = 'D:\StrehlCaptures\stack-1795947971615-23060'
$fs = 0..3 | ForEach-Object { "$g\frame-{0:D6}.ARW.straw" -f (621 + $_) }
$exe = 'C:\dev\blog\death-of-software\projects\strehl\target\release\examples\n11-bench.exe'
$env:RAYON_NUM_THREADS = $Threads
$r = @{}
foreach ($reps in 1, 6) {
    $p = Start-Process $exe -ArgumentList (@("$reps") + $fs) -NoNewWindow -PassThru -RedirectStandardOutput "C:\strehl-scratch\owed\cb-$reps.txt" -RedirectStandardError "C:\strehl-scratch\owed\cb-$reps.err"
    $null = $p.Handle
    $p.WaitForExit()
    $r[$reps] = $p.TotalProcessorTime.TotalSeconds
    "reps $reps cpu $([math]::Round($r[$reps],1)) s; " + ((Get-Content "C:\strehl-scratch\owed\cb-$reps.txt") -match 'assemble|checksum' -join ' | ')
}
"cpu per assembly at $Threads threads: $([math]::Round(($r[6]-$r[1])/5, 2)) s"
Remove-Item Env:RAYON_NUM_THREADS
Remove-Item C:\strehl-scratch\owed\cb-*.txt, C:\strehl-scratch\owed\cb-*.err
