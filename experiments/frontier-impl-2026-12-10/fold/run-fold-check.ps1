# The workflow's fold check for this fold, run from the repository root:
#   git show c54f5895f:docs/research/SYNTHESIS.md > <scratch>\SYNTHESIS-main.md
#   & experiments\frontier-impl-2026-12-10\fold\run-fold-check.ps1 <scratch> <output file>
# The sources are every record and review the fold cites, and SYNTHESIS as on main (the folded file
# would count the new rows as their own source). Prints the checker's exit code.
param([Parameter(Mandatory)] [string] $Scratch, [Parameter(Mandatory)] [string] $Out)
$d = 'experiments/frontier-impl-2026-12-10'
$src = @(
 'gate-windows.md','reviews/gate-windows.md','reviews/p4a.md','README.md',
 'restore-gear.md','reviews/restore-gear.md','restore-plan.md','reviews/restore-plan.md',
 'restore-short.md','reviews/restore-short.md','reviews/restore-short-2.md',
 'p4b.md','reviews/p4b.md','reviews/screen-rest.md',
 'reviews/rework-c6-c1.md','expose-long.md','reviews/expose-long.md',
 'matched-fusion.md','reviews/matched-fusion.md',
 'rig-night4.md','frame-blur.md','reviews/frame-blur.md','night6-analysis.md','reviews/night6-analysis.md',
 'finish-export.md','reviews/finish-export.md','f4-proto.md','p2-hits.md','f3-focus.md',
 'relief.md','reviews/relief.md','d6-gainmap.md','reviews/d6-gainmap.md','d6-gainmap-timing.md',
 'step-thin.md','reviews/step-thin.md'
) | ForEach-Object { "$d/$_" }
$src += (Join-Path $Scratch 'SYNTHESIS-main.md')
$result = python -I experiments/ORCH-drift-check/fold_check.py "$d/fold-synthesis.py" @src 2>&1
$code = $LASTEXITCODE
$result | Out-File -Encoding utf8 $Out
"fold_check exit $code"
