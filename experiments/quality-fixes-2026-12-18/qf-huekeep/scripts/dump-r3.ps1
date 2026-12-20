# Lane qf-huekeep round 3: dumps of the five pictures and the published green-gold scarab with
# STREHL_HDR_SHOULDER=hue-light, capped (the product's arm 6 is then hue-light), with the head4 harness. Each waits for 16 GB of memory available, then runs
# dump.ps1 (which checks the quiet flag and wow=0).
$s = 'C:\strehl-scratch\impl\qf-huekeep'
$env:RAYON_NUM_THREADS = '8'
Remove-Item Env:QFK_FULL -ErrorAction SilentlyContinue
$pics = [ordered]@{
  'dragonfly' = 'C:\strehl-scratch\impl\restack\dragonfly\master.tiff'
  'green-scarab' = 'C:\strehl-scratch\impl\restack\green-scarab\master.tiff'
  'glitter-weevil' = 'C:\strehl-scratch\impl\restack\glitter-weevil\master.tiff'
  'butterfly' = 'C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff'
  'green-gold-scarab' = 'C:\strehl-scratch\impl\restack\green-gold-scarab\master.tiff'
  'green-gold-pub' = 'C:\strehl-scratch\impl\qf-huekeep\published-green-gold\master.tiff'
}
foreach ($k in $pics.Keys) {
  while ((Get-Counter '\Memory\Available MBytes').CounterSamples.CookedValue -lt 16000) { Start-Sleep -Seconds 60 }
  powershell -NoProfile -ExecutionPolicy Bypass -File $s\scripts\dump.ps1 head4 "r3-$k" $pics[$k] "$s\recipes\$k.json" hue-light
}
