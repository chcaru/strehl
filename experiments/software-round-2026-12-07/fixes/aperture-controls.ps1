# Fixes lane, item 2: the aperture check's missing controls on the butterfly stacks (review 2026-12-07
# section 4). Read-only on the captures; JSON to the scratch folder.
#   placebo-*  one aperture's base frames against its highlight-tier frames (another shutter, the same
#              optics), the highlight arm labelled narrower (1100) and, separately, wider (560): must read
#              about 1.00 (it cannot be told from the base).
#   plant-*    the f/8 base frames against themselves blurred by a Gaussian (sigma in lattice samples),
#              labelled f/11 (narrower): must read the plant's transfer and lose, f/8 chosen.
#   wideplant-* the same blurred frames labelled f/5.6 (wider): the tie margin's behaviour on real frames.
#   whole      the recorded whole-stack compare, f/8 over f/5.6, under the new margin.
# Usage: aperture-controls.ps1 -Cli <strehl.exe> -Out <folder> [-Only <run>,...]
param([Parameter(Mandatory)][string]$Cli, [Parameter(Mandatory)][string]$Out, [string[]]$Only)
$f56 = 'D:\StrehlCaptures\stack-1796590004308-2293'
$f8 = 'D:\StrehlCaptures\stack-1796648455445-2293'
New-Item -ItemType Directory -Force $Out | Out-Null
$env:STREHL_CACHE_DIR = Join-Path $Out 'cache'
$runs = [ordered]@{
    'whole'           = @('--arm', "560=$f56", '--arm', "800=$f8", '--reference', '560', '--shift', '800=6,10')
    'placebo-f8-narrow' = @('--arm', "800=$f8", '--arm', "1100=$f8", '--tier', '800=base', '--tier', '1100=highlight', '--reference', '800')
    'placebo-f8-wide'   = @('--arm', "800=$f8", '--arm', "560=$f8", '--tier', '800=base', '--tier', '560=highlight', '--reference', '800')
    'placebo-f56-narrow' = @('--arm', "560=$f56", '--arm', "800=$f56", '--tier', '560=base', '--tier', '800=highlight', '--reference', '560')
    'plant-0.3'       = @('--arm', "800=$f8", '--arm', "1100=$f8", '--tier', '800=base', '--tier', '1100=base', '--plant-blur', '1100=0.3', '--reference', '800')
    'plant-0.5'       = @('--arm', "800=$f8", '--arm', "1100=$f8", '--tier', '800=base', '--tier', '1100=base', '--plant-blur', '1100=0.5', '--reference', '800')
    'wideplant-0.18'  = @('--arm', "800=$f8", '--arm', "560=$f8", '--tier', '800=base', '--tier', '560=base', '--plant-blur', '560=0.18', '--reference', '800')
    'wideplant-0.24'  = @('--arm', "800=$f8", '--arm', "560=$f8", '--tier', '800=base', '--tier', '560=base', '--plant-blur', '560=0.24', '--reference', '800')
    'wideplant-0.3'   = @('--arm', "800=$f8", '--arm', "560=$f8", '--tier', '800=base', '--tier', '560=base', '--plant-blur', '560=0.3', '--reference', '800')
}
foreach ($name in $runs.Keys) {
    if ($Only -and $name -notin $Only) { continue }
    $json = Join-Path $Out "$name.json"
    $t = Get-Date
    & $Cli aperture-check @($runs[$name]) --json $json *> (Join-Path $Out "$name.log")
    $code = $LASTEXITCODE
    '{0}: exit {1}, {2:N0} s' -f $name, $code, ((Get-Date) - $t).TotalSeconds
}
Remove-Item -Recurse -Force $env:STREHL_CACHE_DIR -ErrorAction SilentlyContinue
