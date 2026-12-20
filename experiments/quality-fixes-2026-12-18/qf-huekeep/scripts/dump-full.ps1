# Lane qf-huekeep: whole-frame dumps (QFK_FULL) with the switch `hue`, one picture at a time, with the
# rebuilt harness (bin\head2-tests.exe). Waits for 16 GB of memory available before each.
$s = 'C:\strehl-scratch\impl\qf-huekeep'
$env:RAYON_NUM_THREADS = '8'
$env:QFK_FULL = '1'
$pics = [ordered]@{
  'dragonfly' = 'C:\strehl-scratch\impl\restack\dragonfly\master.tiff'
  'green-scarab' = 'C:\strehl-scratch\impl\restack\green-scarab\master.tiff'
  'butterfly' = 'C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff'
  'glitter-weevil' = 'C:\strehl-scratch\impl\restack\glitter-weevil\master.tiff'
}
foreach ($k in $pics.Keys) {
  while ((Get-Counter '\Memory\Available MBytes').CounterSamples.CookedValue -lt 16000) { Start-Sleep -Seconds 60 }
  powershell -NoProfile -ExecutionPolicy Bypass -File $s\scripts\dump.ps1 head2 "full-$k" $pics[$k] "$s\recipes\$k.json" hue
}
