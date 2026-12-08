# Item 4.2 attribution: the restoration designs its gain from the half-stacks' noise, so it adapts
# to the lift (designed rise x1.90 -> x2.06 on the scarab). With it off, the masters carry the
# lift's own effect. Then the halves analysis again, with whole-band noise totals.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$out = 'C:\strehl-scratch\sw\fixes\site-lift\out'
$res = 'C:\strehl-scratch\sw\fixes\site-lift\results'
$stacks = @{ 's1' = 'D:\StrehlCaptures\stack-1796268703331-23913'; 's2' = 'D:\StrehlCaptures\stack-1796590004308-2293' }
foreach ($k in @('s1', 's2')) {
    foreach ($lift in @('off', 'on')) {
        $tag = "$k-$lift-unrestored"
        python "$here\render.py" $tag $stacks[$k] "STREHL_SITE_LIFT=$lift" 'STREHL_GLINT_LAYER=off' 'STREHL_OPTICAL_RESTORE=off'
        if ($LASTEXITCODE -ne 0) { throw "$tag exit $LASTEXITCODE" }
    }
    "== $k unrestored masters"
    python "$here\diff-masters.py" "$out\$k-on-unrestored\master.tiff" "$out\$k-off-unrestored\master.tiff"
    "== $k unrestored flat noise, on against off"
    python "$here\flat-noise.py" "$out\$k-off-unrestored\master.tiff" "$out\$k-on-unrestored\master.tiff" "--out=$res\$k-flat-unrestored.json"
    "== $k halves again, with totals"
    python "$here\halves-full.py" "$out\$k-off\halves" "$out\$k-on\halves" "--out=$res\$k-halves.json"
}
