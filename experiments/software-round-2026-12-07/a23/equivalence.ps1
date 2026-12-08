# Does the check's guard change anything under the default? Render the default
# (STREHL_HIGHLIGHT_ROW_TERM unset) with this branch's binary and with the same branch built with
# the guard reverted (strehl-noreach.exe), as one arm pair under render.lock (render-lock.ps1),
# and compare the linear masters' and results' bytes.
#   pwsh equivalence.ps1 -Tag <t> -Capture <capture>
param([string]$Tag, [string]$Capture)
. "$PSScriptRoot\render-lock.ps1"
$out = 'C:\strehl-scratch\sw\a23\out'
Enter-RenderLock "equivalence pair $Tag"
try {
    python "$PSScriptRoot\render.py" "eq-new-$Tag" $Capture --keep 2>&1
    python "$PSScriptRoot\render.py" "eq-noreach-$Tag" $Capture --keep --cli=C:/strehl-scratch/sw/a23/strehl-noreach.exe 2>&1
} finally {
    Exit-RenderLock
}
foreach ($f in 'master', 'result') {
    $a = (Get-FileHash "$out\eq-new-$Tag\$f.tiff").Hash
    $b = (Get-FileHash "$out\eq-noreach-$Tag\$f.tiff").Hash
    Write-Output "$Tag $f new $a noreach $b $(if ($a -eq $b) { 'IDENTICAL' } else { 'DIFFER' })"
}
Remove-Item -Recurse -Force "$out\eq-new-$Tag", "$out\eq-noreach-$Tag"
