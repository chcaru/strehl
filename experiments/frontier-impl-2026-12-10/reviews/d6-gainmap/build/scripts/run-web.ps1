# Review of the d6-gainmap build: the owner's Web preset three ways (today's HDR file, plain SDR, gain map) and the
# uncoded renditions, by the lane's example built from 7710e5465, for the three pictures (masters and recipes read only).
$r = 'C:\strehl-scratch\impl\review-d6b'
$pics = @{ harl = 'strehl-1795373067952-16708-0'; moth = 'strehl-1796662060204-26336-0'; scarab = 'strehl-1796501579584-8236-0' }
foreach ($t in 'harl', 'moth', 'scarab') {
    $src = "C:\Users\chris\Pictures\Strehl\$($pics[$t])"
    New-Item -ItemType Directory -Force "$r\web\$t" | Out-Null
    Copy-Item "$src\result.strehl-edits.json" "$r\web\$t\recipe.json"
    & "$r\bin\gainmap-web.exe" "$src\master.tiff" "$r\web\$t\recipe.json" "$r\web\$t" 2>&1 | Out-String
    "$t exit $LASTEXITCODE"
}
