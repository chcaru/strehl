# Review of the d6-gainmap build: off identity spot check. The harlequin through candidate 10's CLI and this build's
# (switch unset, and STREHL_GAIN_MAP=on without --gain-map), HDR AVIF and JPEG; SHA-256 of each.
$r = 'C:\strehl-scratch\impl\review-d6b'
$src = 'C:\Users\chris\Pictures\Strehl\strehl-1795373067952-16708-0'
New-Item -ItemType Directory -Force "$r\ident" | Out-Null
Copy-Item "$src\result.strehl-edits.json" "$r\ident\recipe.json"
$c10 = 'C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe'
Copy-Item $c10 "$r\bin\c10-strehl-cli.exe"
foreach ($arm in @(@('c10', "$r\bin\c10-strehl-cli.exe", ''), @('build', "$r\bin\strehl.exe", ''), @('build-switch-on', "$r\bin\strehl.exe", 'on'))) {
    $env:STREHL_GAIN_MAP = $arm[2]
    & $arm[1] develop --recipe "$r\ident\recipe.json" --hdr --quality 90 --speed 10 --out "$r\ident\$($arm[0])-hdr.avif" "$src\master.tiff" *> $null
    "$($arm[0]) hdr exit $LASTEXITCODE"
    & $arm[1] develop --recipe "$r\ident\recipe.json" --out "$r\ident\$($arm[0]).jpg" "$src\master.tiff" *> $null
    "$($arm[0]) jpg exit $LASTEXITCODE"
}
Remove-Item Env:STREHL_GAIN_MAP
& "$r\bin\strehl.exe" develop --recipe "$r\ident\recipe.json" --gain-map --quality 90 --speed 10 --out "$r\ident\refused.avif" "$src\master.tiff" 2>&1 | Select-Object -Last 1
"gain-map without switch exit $LASTEXITCODE, file left: $(Test-Path "$r\ident\refused.avif")"
Get-FileHash "$r\ident\*.avif", "$r\ident\*.jpg" | ForEach-Object { '{0} {1}' -f $_.Hash.ToLower(), (Split-Path $_.Path -Leaf) }
