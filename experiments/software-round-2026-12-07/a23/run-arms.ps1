# Render every arm of A23 on one stack, one render at a time, keeping the masters for
# glint-quality.py and the traces for engine-terms.py; result.tiff is deleted (not used).
# Each render holds render.lock and waits while anyone holds host-quiet.lock (render-lock.ps1).
#   pwsh run-arms.ps1 -Tag <tag> -Capture <capture> -Arms a,b,...
param([string]$Tag, [string]$Capture, [string[]]$Arms)
. "$PSScriptRoot\render-lock.ps1"
$out = 'C:\strehl-scratch\sw\a23\out'
foreach ($a in $Arms) {
    Enter-RenderLock "$a-$Tag"
    try {
        python "$PSScriptRoot\render.py" "$a-$Tag" $Capture "STREHL_HIGHLIGHT_ROW_TERM=$a" STREHL_HIGHLIGHT_ROW_TERM_TRACE=1 "STREHL_HIGHLIGHT_REPORT=$out\$a-$Tag.fusion.jsonl" --keep 2>&1
    } finally {
        Exit-RenderLock
    }
    Remove-Item -Force "$out\$a-$Tag\result.tiff" -ErrorAction SilentlyContinue
}
