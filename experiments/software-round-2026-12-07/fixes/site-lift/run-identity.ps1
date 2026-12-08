# Item 4.1: one frame (STREHL_ONLY_FRAME=100), restoration off, lift on against off, under the
# default hull and with the hull off. Site lift on the twelve-plane fold; green pair on the
# four-plane fold (STREHL_CARRY_RGB=off). Then the masters compared sample for sample.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$s1 = 'D:\StrehlCaptures\stack-1796268703331-23913'
$out = 'C:\strehl-scratch\sw\fixes\site-lift\out'
$base = @('STREHL_ONLY_FRAME=100', 'STREHL_OPTICAL_RESTORE=off')
$arms = @(
    @('id-site-on-hull', 'STREHL_SITE_LIFT=on'),
    @('id-site-off-hull', 'STREHL_SITE_LIFT=off'),
    @('id-site-on-free', 'STREHL_SITE_LIFT=on', 'STREHL_HULL=unclamped'),
    @('id-site-off-free', 'STREHL_SITE_LIFT=off', 'STREHL_HULL=unclamped'),
    @('id-pair-on-free', 'STREHL_GREEN_PAIR_LIFT=on', 'STREHL_HULL=unclamped', 'STREHL_CARRY_RGB=off'),
    @('id-pair-off-free', 'STREHL_GREEN_PAIR_LIFT=off', 'STREHL_HULL=unclamped', 'STREHL_CARRY_RGB=off'),
    # The failing input for the comparison: the whole stack, hull off, site lift on against off
    # (the lift must change samples where the weights vary).
    @('all-site-on-free', 'STREHL_SITE_LIFT=on', 'STREHL_HULL=unclamped', 'STREHL_OPTICAL_RESTORE=off'),
    @('all-site-off-free', 'STREHL_SITE_LIFT=off', 'STREHL_HULL=unclamped', 'STREHL_OPTICAL_RESTORE=off')
)
foreach ($a in $arms) {
    $tag = $a[0]
    $sw = $a[1..($a.Length - 1)]
    if ($tag.StartsWith('id-')) { $sw = $base + $sw }
    python "$here\render.py" $tag $s1 @sw
    if ($LASTEXITCODE -ne 0) { throw "$tag exit $LASTEXITCODE" }
}
foreach ($p in @('id-site-on-hull,id-site-off-hull', 'id-site-on-free,id-site-off-free', 'id-pair-on-free,id-pair-off-free', 'all-site-on-free,all-site-off-free')) {
    $x, $y = $p.Split(',')
    "== $x vs $y"
    python "$here\diff-masters.py" "$out\$x\master.tiff" "$out\$y\master.tiff"
}
