# Items 4.2 and 4.3: the scarab and the butterfly, site lift off and on, everything else at the
# default except STREHL_GLINT_LAYER=off (the root's decision of 2026-12-07; it blends after the
# merge and would be the same in both arms). Half-stacks dumped (STREHL_HALVES_DUMP, written
# before restoration and colour; needs the restoration active, which is the default).
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$out = 'C:\strehl-scratch\sw\fixes\site-lift\out'
$res = 'C:\strehl-scratch\sw\fixes\site-lift\results'
New-Item -ItemType Directory -Force $res | Out-Null
$stacks = @{ 's1' = 'D:\StrehlCaptures\stack-1796268703331-23913'; 's2' = 'D:\StrehlCaptures\stack-1796590004308-2293' }
foreach ($k in @('s1', 's2')) {
    foreach ($lift in @('off', 'on')) {
        $tag = "$k-$lift"
        python "$here\render.py" $tag $stacks[$k] "STREHL_SITE_LIFT=$lift" 'STREHL_GLINT_LAYER=off' "STREHL_HALVES_DUMP=$out\$tag\halves"
        if ($LASTEXITCODE -ne 0) { throw "$tag exit $LASTEXITCODE" }
    }
    "== $k masters"
    python "$here\diff-masters.py" "$out\$k-on\master.tiff" "$out\$k-off\master.tiff"
    "== $k flat noise, planted control (5 % of level)"
    python "$here\flat-noise.py" "$out\$k-off\master.tiff" --plant=0.05 "--out=$res\$k-flat-plant.json"
    "== $k flat noise, on against off"
    python "$here\flat-noise.py" "$out\$k-off\master.tiff" "$out\$k-on\master.tiff" "--out=$res\$k-flat.json"
    "== $k halves at photosite resolution, reference off"
    python "$here\halves-full.py" "$out\$k-off\halves" "$out\$k-on\halves" "--out=$res\$k-halves.json"
}
