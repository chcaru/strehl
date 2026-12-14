# Review of lane screen-rest, D6 follow-up: the owner's recipe through candidate 10's CLI, once as an HDR AVIF
# (PQ, Rec.2020, as the owner's Web preset writes) and once as an SDR AVIF (sRGB), full size, same quality.
$s = 'C:\strehl-scratch\impl\review-screen2'
$exe = "$s\bin\strehl-cli.exe"
$pics = @{ harl = 'strehl-1795373067952-16708-0'; moth = 'strehl-1796662060204-26336-0'; scarab = 'strehl-1796501579584-8236-0' }
foreach ($t in $pics.Keys) {
    $src = "C:\Users\chris\Pictures\Strehl\$($pics[$t])"
    New-Item -ItemType Directory -Force "$s\files\$t" | Out-Null
    Copy-Item "$src\result.strehl-edits.json" "$s\files\$t\recipe.json"
    & $exe develop --recipe "$s\files\$t\recipe.json" --hdr --quality 90 --speed 8 --out "$s\files\$t\hdr.avif" "$src\master.tiff" 2>&1 | Select-Object -Last 2
    "$t hdr exit $LASTEXITCODE"
    & $exe develop --recipe "$s\files\$t\recipe.json" --quality 90 --speed 8 --out "$s\files\$t\sdr.avif" "$src\master.tiff" 2>&1 | Select-Object -Last 2
    "$t sdr exit $LASTEXITCODE"
}
