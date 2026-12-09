# Outline lane, after rebasing fix2/outline on origin/main: release CLIs of origin/main (base2) and of
# the branch (fix2), renders of the butterfly, the green scarab and M1 with both, then the tests,
# clippy and byte-freeze (checks.ps1, byte-freeze.ps1). Run from the worktree root (C:\strehl-wt\outline).
param([string]$Base = 'origin/main', [string]$Branch = 'fix2/outline')
if (Test-Path C:\strehl-scratch\sw\locks\host-quiet.lock) { 'host-quiet held'; exit 3 }
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\sw\fix2-outline'
$env:NASM = 'C:/Users/chris/AppData/Local/bin/NASM/nasm.exe'
$bin = 'C:\strehl-scratch\sw\fix2-outline\bin'
foreach ($arm in @(@('base2', $Base), @('fix2', $Branch))) {
    git checkout --quiet --detach $arm[1]
    "checkout $($arm[0]) $(git rev-parse --short HEAD)"
    cargo build --locked --release -j 8 -p strehl-cli --bin strehl *> "C:\strehl-scratch\sw\fix2-outline\build-$($arm[0]).log"
    $rc = $LASTEXITCODE
    "build $($arm[0]) exit $rc"
    Select-String -Path "C:\strehl-scratch\sw\fix2-outline\build-$($arm[0]).log" -Pattern 'Compiling strehl-cli' | ForEach-Object { $_.Line }
    if ($rc -ne 0) { git checkout --quiet $Branch; exit $rc }
    Copy-Item C:\strehl-scratch\sw\fix2-outline\release\strehl.exe "$bin\strehl-$($arm[0]).exe"
}
git checkout --quiet $Branch
"back on $(git rev-parse --abbrev-ref HEAD) $(git rev-parse --short HEAD)"
$stacks = @(
    @('butterfly', 'D:/StrehlCaptures/stack-1796648455445-2293'),
    @('scarab', 'D:/StrehlCaptures/stack-1796268703331-23913'),
    @('m1', 'D:/StrehlCaptures/stack-1796815577662-6379')
)
foreach ($s in $stacks) {
    foreach ($arm in 'base2', 'fix2') {
        python -I experiments/fixes2-2026-12-09/outline/render.py "$bin/strehl-$arm.exe" "$arm-$($s[0])" $s[1]
        "render $arm-$($s[0]) exit $LASTEXITCODE"
    }
}
& ./experiments/fixes2-2026-12-09/outline/checks.ps1
& ./experiments/fixes2-2026-12-09/outline/byte-freeze.ps1
