$lib = 'C:\Users\chris\Pictures\Strehl'
$dst = 'C:\strehl-scratch\impl\qf-hdrneg\recipes'
New-Item -ItemType Directory -Force $dst | Out-Null
$map = [ordered]@{
  'moth'              = 'strehl-1796662060204-26336-0'
  'green-gold-scarab' = 'strehl-1796517716087-30520-0'
  'green-scarab'      = 'strehl-1796501579584-8236-0'
  'glitter-weevil'    = 'strehl-1796502948836-8236-1'
  'dragonfly'         = 'strehl-1795715293316-42828-0'
}
foreach ($k in $map.Keys) {
  $src = Join-Path (Join-Path $lib $map[$k]) 'result.strehl-edits.json'
  $item = Get-Item -LiteralPath $src
  Copy-Item -LiteralPath $src -Destination (Join-Path $dst "$k.json")
  "{0}`t{1}`t{2}`t{3}" -f $k, $src, $item.Length, $item.LastWriteTime.ToString('s')
  $m = Join-Path (Join-Path $lib $map[$k]) 'master.tiff'
  if (Test-Path -LiteralPath $m) { $mi = Get-Item -LiteralPath $m; "  library master {0} {1}" -f $mi.Length, $mi.LastWriteTime.ToString('s') } else { '  no library master.tiff' }
}
