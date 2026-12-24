"""The review's whole.py for the rule and for the floor, then measure.py: one subject.

    python -B meas.py <tag> <default> <rule> <floor> <scan folder> <out folder> [dfly|st|jav|weevil]        under the lock: about 6 GB
"""
import pathlib
import subprocess
import sys

H = 'C:/strehl-scratch/impl/wt/'
V = H + 'qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts/whole.py'
t, d, r, f, s, o, *extra = sys.argv[1:]
n = [pathlib.Path(o) / ('whole-%s-%s.npz' % (t, a)) for a in ('rule', 'floor')]
for a, m, z in zip(('rule', 'floor'), (r, f), n):
    if a == 'floor' or not z.exists():
        subprocess.run([sys.executable, '-B', V, t + '-' + a, d, m, s, o], check=True)
subprocess.run([sys.executable, '-B', str(pathlib.Path(__file__).with_name('measure.py')), t, d, r, f, s, *map(str, n), *extra], check=True)
