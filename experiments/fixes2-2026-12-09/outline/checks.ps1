# Outline lane: tests and clippy for the four changed crates (logs in C:\strehl-scratch\sw\fix2-outline\checks).
# Run from the worktree root. Exit codes are captured before any filtering.
if (Test-Path C:\strehl-scratch\sw\locks\host-quiet.lock) { 'host-quiet held'; exit 3 }
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\sw\fix2-outline'
$env:NASM = 'C:/Users/chris/AppData/Local/bin/NASM/nasm.exe'
$logs = 'C:\strehl-scratch\sw\fix2-outline\checks'
New-Item -ItemType Directory -Force $logs | Out-Null
$steps = @(
    @('test-core', @('test', '--locked', '-j', '8', '-p', 'strehl-core')),
    @('test-capture', @('test', '--locked', '-j', '8', '-p', 'strehl-capture')),
    @('test-cli', @('test', '--locked', '-j', '8', '-p', 'strehl-cli', '--lib', '--bins', '--tests', '--no-fail-fast')),
    @('test-ui', @('test', '--locked', '-j', '8', '-p', 'strehl-ui', '--no-fail-fast')),
    @('clippy-core', @('clippy', '--locked', '-j', '8', '-p', 'strehl-core', '--all-targets', '--no-deps', '--', '-D', 'warnings')),
    @('clippy-capture', @('clippy', '--locked', '-j', '8', '-p', 'strehl-capture', '--all-targets', '--no-deps', '--', '-D', 'warnings')),
    @('clippy-cli', @('clippy', '--locked', '-j', '8', '-p', 'strehl-cli', '--lib', '--bins', '--tests', '--no-deps', '--', '-D', 'warnings')),
    @('clippy-ui', @('clippy', '--locked', '-j', '8', '-p', 'strehl-ui', '--all-targets', '--no-deps', '--', '-D', 'warnings'))
)
foreach ($s in $steps) {
    $name = $s[0]
    cargo @($s[1]) *> "$logs\$name.log"
    $rc = $LASTEXITCODE
    "$name exit $rc"
}
