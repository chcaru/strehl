param([string]$tag, [string]$switch = '')
# Lane qf-huekeep: qfk_dump of the four other pictures with the <tag> test binary, one at a time.
$s = 'C:\strehl-scratch\impl\qf-huekeep'
$env:RAYON_NUM_THREADS = '8'
$pics = [ordered]@{
  'green-scarab' = 'C:\strehl-scratch\impl\restack\green-scarab\master.tiff'
  'glitter-weevil' = 'C:\strehl-scratch\impl\restack\glitter-weevil\master.tiff'
  'butterfly' = 'C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff'
  'green-gold-scarab' = 'C:\strehl-scratch\impl\restack\green-gold-scarab\master.tiff'
}
foreach ($k in $pics.Keys) {
  while ($true) {
    $avail = (Get-Counter '\Memory\Available MBytes').CounterSamples.CookedValue
    if ($avail -gt 16000) { break }
    Start-Sleep -Seconds 60
  }
  powershell -NoProfile -ExecutionPolicy Bypass -File $s\scripts\dump.ps1 $tag "$tag-$k" $pics[$k] "$s\recipes\$k.json" $switch
}
