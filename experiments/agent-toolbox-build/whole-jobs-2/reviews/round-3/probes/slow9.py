"""9 GB planted, and the whole set on two cores: so a development takes longer than the fifth of a second before the first look."""
import subprocess, sys
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-wholejobs3/scripts/bench'); import pace, psutil
psutil.Process().cpu_affinity([30, 31])
with pace.Started([sys.executable, '-B', *sys.argv[1:]], stdout=sys.stdout, stderr=subprocess.STDOUT) as p: sys.exit(p.wait())
