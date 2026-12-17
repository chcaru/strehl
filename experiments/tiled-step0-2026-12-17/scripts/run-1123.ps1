# Lane step0-analysis: the 2026-11-23 positive control, one half-stack at a time to hold C: above 100 GB free.
# For each capture (X = the close tile, Y = the life-size stack; the owner's library on D:, read only): copy the odd
# planes to scratch, render them restoration off (the estimator's half) and restoration on (only for the depth map
# that selects tiles), delete the copy; then the even planes, restoration off; delete the copy.
$ErrorActionPreference = 'Stop'
$S = 'C:\strehl-scratch\impl\wt\step0-analysis\experiments\tiled-step0-2026-12-17\scripts'
$A = 'C:\strehl-scratch\impl\step0-analysis\arms'
$exe = 'C:\strehl-scratch\impl\step0-analysis\bin\strehl-cli.exe'
$seed = 'C:\strehl-scratch\impl\step0-analysis\store-seed'
$src = @{ X = 'D:\StrehlCaptures\stack-1795476520452-8651'; Y = 'D:\StrehlCaptures\stack-1795460665629-8651' }
function Invoke-Render($tag, $dir, [string[]]$kv) {
  while ($true) {
    python -I "$S\render.py" $tag $exe $dir @kv
    $rc = $LASTEXITCODE
    "$(Get-Date -Format HH:mm:ss) $tag exit $rc"
    if ($rc -eq 4) { Start-Sleep 180; continue }
    if ($rc -ne 0) { throw "$tag exit $rc" }
    break
  }
}
foreach ($w in 'X', 'Y') {
  foreach ($half in @(@('odd', 'first=1'), @('even', 'first=2'))) {
    $name = "$w-$($half[0])"
    $dir = Join-Path $A $name
    $free = (Get-PSDrive C).Free / 1e9
    "$(Get-Date -Format HH:mm:ss) $name copy starts, C: free $([Math]::Round($free,1)) GB"
    if ($free -lt 120) { throw "C: free $free GB under 120 before a 15 GB copy" }
    python -I "$S\arm.py" $src[$w] $dir $half[1] 'keep=2' 'mode=copy'
    if ($LASTEXITCODE -ne 0) { throw "copy $name failed" }
    "$(Get-Date -Format HH:mm:ss) $name copied, C: free $([Math]::Round((Get-PSDrive C).Free / 1e9,1)) GB"
    Invoke-Render $name $dir @('STREHL_OPTICAL_RESTORE=off')
    if ($half[0] -eq 'odd') {
      Invoke-Render "$name-r" $dir @("STORE_IN=$seed\optical-cutoffs.json", "CHOICES_IN=$seed\optical-restore-choices.json")
    }
    Get-ChildItem -LiteralPath $dir -Filter 'frame-*.ARW.straw' | Remove-Item -Confirm:$false
    Remove-Item -LiteralPath $dir -Recurse -Confirm:$false
    "$(Get-Date -Format HH:mm:ss) $name copy deleted, C: free $([Math]::Round((Get-PSDrive C).Free / 1e9,1)) GB"
  }
}
