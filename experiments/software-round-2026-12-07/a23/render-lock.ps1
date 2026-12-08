# Shared by this lane's render scripts: take C:\strehl-scratch\sw\locks\render.lock atomically
# (lane and time inside), but only while nobody holds host-quiet.lock (whose holder renders and
# builds alone); poll every 45 s. Re-checks host-quiet after taking render.lock and backs off if
# it appeared meanwhile. The round's rule from 2026-12-07 19:20 (locks\README.txt).
$script:RenderLock = 'C:\strehl-scratch\sw\locks\render.lock'
$script:QuietLock = 'C:\strehl-scratch\sw\locks\host-quiet.lock'

function Enter-RenderLock([string]$What) {
    while ($true) {
        if (-not (Test-Path $script:QuietLock)) {
            try {
                $f = [System.IO.File]::Open($script:RenderLock, 'CreateNew', 'Write')
                $b = [System.Text.Encoding]::UTF8.GetBytes("a23 $(Get-Date -Format s) $What`n")
                $f.Write($b, 0, $b.Length)
                $f.Close()
                if (-not (Test-Path $script:QuietLock)) { return }
                Remove-Item -Force $script:RenderLock -ErrorAction SilentlyContinue
            } catch [System.IO.IOException] {
            }
        }
        Start-Sleep -Seconds 45
    }
}

function Exit-RenderLock {
    # Only this lane's lock is removed.
    if ((Get-Content $script:RenderLock -ErrorAction SilentlyContinue) -like 'a23 *') {
        Remove-Item -Force $script:RenderLock -ErrorAction SilentlyContinue
    }
}
