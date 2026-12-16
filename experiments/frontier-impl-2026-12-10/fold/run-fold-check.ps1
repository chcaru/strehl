# The workflow's fold check for this fold, run from the repository root:
#   & experiments\frontier-impl-2026-12-10\fold\run-fold-check.ps1 <scratch> <output file>
# The sources are every record and review the fold cites, and SYNTHESIS, each as it stood at main
# c54f5895f, the commit the fold read: the folded SYNTHESIS would count the new rows as their own
# source, and records corrected after the review would not be what was read. They are written to
# <scratch>\src\ with `git show` (through cmd, so the bytes are not re-encoded). -Fold names another
# fold script (the red control plants one). Prints the checker's exit code and exits with it.
param(
  [Parameter(Mandatory)] [string] $Scratch,
  [Parameter(Mandatory)] [string] $Out,
  [string] $Fold = "experiments/frontier-impl-2026-12-10/fold-synthesis.py"
)
$base = 'c54f5895f'
$d = 'experiments/frontier-impl-2026-12-10'
$names = @(
 'gate-windows.md','reviews/gate-windows.md','reviews/p4a.md','README.md',
 'restore-gear.md','reviews/restore-gear.md','restore-plan.md','reviews/restore-plan.md',
 'restore-short.md','reviews/restore-short.md','reviews/restore-short-2.md',
 'p4b.md','reviews/p4b.md','reviews/screen-rest.md',
 'reviews/rework-c6-c1.md','expose-long.md','reviews/expose-long.md',
 'matched-fusion.md','reviews/matched-fusion.md',
 'rig-night4.md','frame-blur.md','reviews/frame-blur.md','night6-analysis.md','reviews/night6-analysis.md',
 'finish-export.md','reviews/finish-export.md','f4-proto.md','p2-hits.md','f3-focus.md',
 'relief.md','reviews/relief.md','integration.md','briefs/relief.md',
 'd6-gainmap.md','reviews/d6-gainmap.md','d6-gainmap-timing.md',
 'step-thin.md','reviews/step-thin.md','rig-day7.md'
)
$dir = Join-Path $Scratch 'src'
New-Item -ItemType Directory -Force $dir | Out-Null
$src = @()
foreach ($n in $names) {
  $file = Join-Path $dir ($n -replace '/', '__')
  cmd /c "git show ${base}:$d/$n > `"$file`""
  if ($LASTEXITCODE -ne 0) { "git show failed for $n"; exit 2 }
  $src += $file
}
$syn = Join-Path $dir 'SYNTHESIS.md'
cmd /c "git show ${base}:docs/research/SYNTHESIS.md > `"$syn`""
if ($LASTEXITCODE -ne 0) { "git show failed for SYNTHESIS"; exit 2 }
$src += $syn
$result = python -I experiments/ORCH-drift-check/fold_check.py $Fold @src 2>&1
$code = $LASTEXITCODE
$result | Out-File -Encoding utf8 $Out
"fold_check exit $code"
exit $code
