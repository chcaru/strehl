# Outline lane: the byte-freeze test (release) under render.lock (one hold, deleted right after).
# Run from the worktree root.
$lock = 'C:\strehl-scratch\sw\locks\render.lock'
$quiet = 'C:\strehl-scratch\sw\locks\host-quiet.lock'
while ($true) {
    while ((Test-Path $lock) -or (Test-Path $quiet)) { Start-Sleep -Seconds 30 }
    try {
        $fs = [System.IO.File]::Open($lock, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write)
        $bytes = [System.Text.Encoding]::UTF8.GetBytes("fix2-outline-2026-12-09 byte-freeze $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n")
        $fs.Write($bytes, 0, $bytes.Length)
        $fs.Close()
        break
    } catch { continue }
}
try {
    $env:CARGO_TARGET_DIR = 'C:\strehl-scratch\sw\fix2-outline'
    $env:NASM = 'C:/Users/chris/AppData/Local/bin/NASM/nasm.exe'
    cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze *> C:\strehl-scratch\sw\fix2-outline\byte-freeze.log
    $rc = $LASTEXITCODE
} finally {
    Remove-Item $lock -ErrorAction SilentlyContinue
}
"byte-freeze exit $rc"
Select-String -Path C:\strehl-scratch\sw\fix2-outline\byte-freeze.log -Pattern 'Compiling strehl|test result|FAILED|skip' | ForEach-Object { $_.Line }
exit $rc
