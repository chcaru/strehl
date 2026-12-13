"""Review renders, one after another, all CPU fold (no GPU lock)."""
import subprocess
import sys

R = 'C:/strehl-scratch/impl/review-fusion/bin/render.py'
CLI = 'C:/strehl-scratch/impl/review-fusion/bin/strehl-review.exe'
PROD = 'C:/strehl-scratch/frontier/caps/stack-1796903300319-8919'
BFLY = 'D:/StrehlCaptures/stack-1796648455445-2293'
runs = [
    ('prod-offcpu', PROD, ['STREHL_GPU_FOLD=off']),
]
for par in ('even', 'odd'):
    runs.append(('bfly-c10-a0-' + par, BFLY, ['STREHL_GPU_FOLD=off', 'STREHL_FRAME_PARITY=' + par,
                                               'STREHL_OPTICAL_RESTORE_SIGMA=0.67']))
    runs.append(('bfly-c10-p1-' + par, BFLY, ['STREHL_GPU_FOLD=off', 'STREHL_FRAME_PARITY=' + par,
                                               'STREHL_OPTICAL_RESTORE_SIGMA=0.67',
                                               'STREHL_FUSION_LIFTED_EXPONENT=1']))
for tag, cap, env in runs:
    rc = subprocess.run([sys.executable, '-I', R, '--nolock', tag, CLI, cap] + env).returncode
    print('done', tag, rc, flush=True)
