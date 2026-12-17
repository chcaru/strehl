# Lane step0-analysis: the hard-linked arms (same volume, nothing written into any capture folder).
$ErrorActionPreference = 'Stop'
$py = 'python'
$arm = 'C:\strehl-scratch\impl\wt\step0-analysis\experiments\tiled-step0-2026-12-17\scripts\arm.py'
$A = 'C:\strehl-scratch\impl\step0-analysis\arms'
$tile = 'C:\strehl-scratch\impl\rig\caps\night9\stack-1797504313105-91147'
$single = 'C:\strehl-scratch\impl\rig\caps\night9\stack-1797507535283-91147'
$f1 = 'C:\strehl-scratch\impl\rig-night7\arms\F1'
$f2 = 'C:\strehl-scratch\impl\rig-night7\arms\F2'
New-Item -ItemType Directory -Force $A | Out-Null
$jobs = @(
  @('T-odd', $tile, 'first=1', 'keep=2', 'groups=none'),
  @('T-even', $tile, 'first=2', 'keep=2', 'groups=none'),
  @('F1-odd', $f1, 'first=1', 'keep=2', 'groups=none'),
  @('F1-even', $f1, 'first=2', 'keep=2', 'groups=none'),
  @('F2-odd', $f2, 'first=1', 'keep=2', 'groups=none'),
  @('F2-even', $f2, 'first=2', 'keep=2', 'groups=none'),
  @('W-base', $tile, 'first=72', 'last=112', 'groups=none'),
  @('W-odd', $tile, 'first=72', 'last=112', 'keep=2', 'groups=none'),
  @('W-even', $tile, 'first=73', 'last=111', 'keep=2', 'groups=none'),
  @('S-base', $single, 'groups=none'),
  @('S-odd', $single, 'first=1', 'keep=2', 'groups=none'),
  @('S-even', $single, 'first=2', 'keep=2', 'groups=none')
)
foreach ($j in $jobs) {
  $name = $j[0]; $src = $j[1]; $opts = $j[2..($j.Count - 1)]
  & $py -I $arm $src (Join-Path $A $name) @opts
  if ($LASTEXITCODE -ne 0) { throw "arm $name failed: $LASTEXITCODE" }
}
