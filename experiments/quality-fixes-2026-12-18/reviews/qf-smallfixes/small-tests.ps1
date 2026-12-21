# Review qf-smallfixes: head's small-crate tests (outside the lock: strehl-edit, strehl-raw-codec), then repeats.
$ErrorActionPreference = 'Continue'
$env:PATH = "$env:LOCALAPPDATA\bin\NASM;$env:PATH"
Set-Location C:\strehl-scratch\impl\wt\qf-review-smallfixes
$env:CARGO_TARGET_DIR = 'C:\strehl-scratch\impl\wt\qf-smallfixes\target'
$S = 'C:\strehl-scratch\impl\qf-review-smallfixes'
cargo test --locked --jobs 6 -p strehl-edit --lib -- --test-threads 6 *> "$S\t2-edit.log"
Add-Content "$S\t2-edit.log" "EXIT $LASTEXITCODE"
cargo test --locked --jobs 6 -p strehl-raw-codec -- --test-threads 6 *> "$S\t2-codec.log"
Add-Content "$S\t2-codec.log" "EXIT $LASTEXITCODE"
# The test binaries just built, run again and again (no rebuild): any failure or hang is counted.
$edit = Get-ChildItem C:\strehl-scratch\impl\wt\qf-smallfixes\target\debug\deps\strehl_edit-*.exe | Sort-Object LastWriteTime | Select-Object -Last 1
$codec = Get-ChildItem C:\strehl-scratch\impl\wt\qf-smallfixes\target\debug\deps\strehl_raw_codec-*.exe | Sort-Object LastWriteTime | Select-Object -Last 1
"edit binary $($edit.FullName) $($edit.LastWriteTime)" | Out-File "$S\t3-repeat.log"
"codec binary $($codec.FullName) $($codec.LastWriteTime)" | Out-File -Append "$S\t3-repeat.log"
$fail = @{ edit = 0; codec = 0 }
for ($i = 1; $i -le 40; $i++) {
    & $edit.FullName --test-threads 6 *> "$S\t3-edit-run.log"
    $c = $LASTEXITCODE
    if ($c -ne 0) { $fail.edit++; Copy-Item "$S\t3-edit-run.log" "$S\t3-edit-fail-$i.log" }
    & $codec.FullName --test-threads 6 *> "$S\t3-codec-run.log"
    $d = $LASTEXITCODE
    if ($d -ne 0) { $fail.codec++; Copy-Item "$S\t3-codec-run.log" "$S\t3-codec-fail-$i.log" }
    "run $i edit $c codec $d" | Out-File -Append "$S\t3-repeat.log"
}
"failures edit $($fail.edit) of 40, codec $($fail.codec) of 40" | Out-File -Append "$S\t3-repeat.log"
