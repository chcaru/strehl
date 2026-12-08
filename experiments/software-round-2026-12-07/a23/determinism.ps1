# Is a default render reproducible to the byte? Two renders of one capture with the same binary
# (or -Cli for the second), as one pair under render.lock (render-lock.ps1); prints the hashes
# and where the linear masters differ (diff-masters.py). Keeps the masters under out\det-*-<tag>.
#   pwsh determinism.ps1 -Tag <t> -Capture <capture> [-Cli <exe for the second>]
param([string]$Tag, [string]$Capture, [string]$Cli = '')
. "$PSScriptRoot\render-lock.ps1"
$out = 'C:\strehl-scratch\sw\a23\out'
Enter-RenderLock "determinism pair $Tag"
try {
    python "$PSScriptRoot\render.py" "det-a-$Tag" $Capture --keep 2>&1
    if ($Cli) {
        python "$PSScriptRoot\render.py" "det-b-$Tag" $Capture --keep "--cli=$Cli" 2>&1
    } else {
        python "$PSScriptRoot\render.py" "det-b-$Tag" $Capture --keep 2>&1
    }
} finally {
    Exit-RenderLock
}
$a = (Get-FileHash "$out\det-a-$Tag\master.tiff").Hash
$b = (Get-FileHash "$out\det-b-$Tag\master.tiff").Hash
Write-Output "$Tag master a $a b $b $(if ($a -eq $b) { 'IDENTICAL' } else { 'DIFFER' })"
python "$PSScriptRoot\diff-masters.py" "$out\det-a-$Tag\master.tiff" "$out\det-b-$Tag\master.tiff"
Remove-Item -Force "$out\det-a-$Tag\result.tiff", "$out\det-b-$Tag\result.tiff" -ErrorAction SilentlyContinue
