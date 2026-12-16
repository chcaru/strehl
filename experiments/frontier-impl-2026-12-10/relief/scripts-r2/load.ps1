# The processes using CPU over 3 s, for the timing log (lane relief, round 2).
$a = Get-Process | Select-Object Id, Name, CPU
Start-Sleep -Seconds 3
$b = Get-Process | Select-Object Id, Name, CPU
$rows = foreach ($p in $b) {
    $o = $a | Where-Object Id -eq $p.Id
    if ($o -and $p.CPU) { [pscustomobject]@{ Name = $p.Name; Id = $p.Id; Cpu3s = [math]::Round($p.CPU - $o.CPU, 2) } }
}
$top = $rows | Sort-Object Cpu3s -Descending | Select-Object -First 5
"load " + (($top | ForEach-Object { "$($_.Name):$($_.Cpu3s)" }) -join ' ')
