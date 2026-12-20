# Lane qf-huekeep: copy the scripts, settings, small tables, heat maps and owner pairs into the record's
# folder in the worktree (nothing large: no dumps, no full exports).
$s = 'C:\strehl-scratch\impl\qf-huekeep'
$d = 'C:\strehl-scratch\impl\wt\qf-huekeep\experiments\quality-fixes-2026-12-18\qf-huekeep'
New-Item -ItemType Directory -Force "$d\scripts\settings", "$d\tables\dump-meta", "$d\heat", "$d\owner-pairs" | Out-Null
Copy-Item "$s\scripts\*.py", "$s\scripts\*.ps1" "$d\scripts\" -Force
Copy-Item "$s\settings\*.json" "$d\scripts\settings\" -Force
Copy-Item "$s\tables\*.txt" "$d\tables\" -Force
Copy-Item "$s\tables\dump-meta\*.json" "$d\tables\dump-meta\" -Force
Copy-Item "$s\dump\full-*.json" "$d\tables\dump-meta\" -Force
Copy-Item "$s\logs\exports-ledger.tsv" "$d\tables\" -Force
Copy-Item "$s\logs\checks-summary*.txt" "$d\tables\" -Force
Copy-Item "$s\heat\*.png" "$d\heat\" -Force
if (Test-Path "$s\owner-pairs") { Copy-Item "$s\owner-pairs\*" "$d\owner-pairs\" -Force }
Get-ChildItem -Recurse $d | Measure-Object -Property Length -Sum | ForEach-Object { "files {0}, bytes {1}" -f $_.Count, $_.Sum }
# Round 2: the review's measure scripts (copied, adapted), the round-2 pairs and the logs of the batches.
New-Item -ItemType Directory -Force "$d\scripts\rev", "$d\owner-pairs-r2\record-hue" | Out-Null
Copy-Item "$s\scripts\rev\*.py" "$d\scripts\rev\" -Force
Copy-Item "$s\owner-pairs-r2\*.avif", "$s\owner-pairs-r2\captions.txt" "$d\owner-pairs-r2\" -Force
Copy-Item "$s\owner-pairs-r2\record-hue\*.avif" "$d\owner-pairs-r2\record-hue\" -Force
foreach ($b in 1..4) { if (Test-Path "$s\logs\batch-r2-$b.log") { Get-Content "$s\logs\batch-r2-$b.log" | Where-Object { $_ -notmatch '^waiting' } | Set-Content "$d\tables\batch-r2-$b.txt" } }
Copy-Item "$s\logs\checks-r2-summary.txt", "$s\logs\freeze-list-r2-summary.txt" "$d\tables\" -Force
Get-ChildItem -Recurse $d | Measure-Object -Property Length -Sum | ForEach-Object { "after round 2: files {0}, bytes {1}" -f $_.Count, $_.Sum }
# Round 3: the capped form's pairs in two forms, the hue record copies, the batch logs and summaries; the
# published green-gold scarab's master and recipe stay in scratch (the master is 722 MB).
New-Item -ItemType Directory -Force "$d\owner-pairs-r3\form-a", "$d\owner-pairs-r3\form-b", "$d\owner-pairs-r3\record-hue" | Out-Null
Copy-Item "$s\owner-pairs-r3\captions.txt" "$d\owner-pairs-r3\" -Force
foreach ($f in 'form-a', 'form-b', 'record-hue') { Copy-Item "$s\owner-pairs-r3\$f\*.avif" "$d\owner-pairs-r3\$f\" -Force }
Copy-Item "$s\scripts\*.sh" "$d\scripts\" -Force
foreach ($b in 1..4) { if (Test-Path "$s\logs\batch-r3-$b.log") { Get-Content "$s\logs\batch-r3-$b.log" | Where-Object { $_ -notmatch '^waiting' } | Set-Content "$d\tables\batch-r3-$b.txt" } }
Copy-Item "$s\logs\checks-r3-summary.txt" "$d\tables\" -Force
foreach ($a in 'unset', 'hue-light') { Get-Content "$s\logs\freeze-list-$a-r3.log" | Where-Object { $_ -match 'QFK-FREEZE|test result|Compiling strehl-edit' } | Set-Content "$d\tables\freeze-list-$a-r3.txt" }
Get-ChildItem "$s\dump\r3-*.json" | ForEach-Object { Copy-Item $_.FullName "$d\tables\dump-meta\" -Force }
Get-ChildItem -Recurse $d | Measure-Object -Property Length -Sum | ForEach-Object { "after round 3: files {0}, bytes {1}" -f $_.Count, $_.Sum }
