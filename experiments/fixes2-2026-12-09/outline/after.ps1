# Outline lane: build the fixed release CLI, then render M1, E1, the butterfly and the green scarab
# with it (render.py holds render.lock per render). Run from the worktree root.
if (Test-Path C:\strehl-scratch\sw\locks\host-quiet.lock) { 'host-quiet held'; exit 3 }
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\sw\fix2-outline'
$env:NASM = 'C:/Users/chris/AppData/Local/bin/NASM/nasm.exe'
cargo build --locked --release -j 8 -p strehl-cli --bin strehl *> C:\strehl-scratch\sw\fix2-outline\after-build.log
$rc = $LASTEXITCODE
"build exit $rc"
Select-String -Path C:\strehl-scratch\sw\fix2-outline\after-build.log -Pattern 'Compiling strehl' | ForEach-Object { $_.Line }
if ($rc -ne 0) { exit $rc }
Copy-Item C:\strehl-scratch\sw\fix2-outline\release\strehl.exe C:\strehl-scratch\sw\fix2-outline\bin\strehl-fix.exe
$cli = 'C:/strehl-scratch/sw/fix2-outline/bin/strehl-fix.exe'
$runs = @(
    @('fix-m1', 'D:/StrehlCaptures/stack-1796815577662-6379'),
    @('fix-butterfly', 'D:/StrehlCaptures/stack-1796648455445-2293'),
    @('fix-scarab', 'D:/StrehlCaptures/stack-1796268703331-23913')
)
foreach ($r in $runs) {
    python -I experiments/fixes2-2026-12-09/outline/render.py $cli $r[0] $r[1]
    "render $($r[0]) exit $LASTEXITCODE"
}
