"""Second review renders, one after another. CPU-fold runs take no GPU lock; the one GPU run takes it."""
import subprocess
import sys

R = 'C:/strehl-scratch/impl/review-fusion/bin/render.py'
CLI = 'C:/strehl-scratch/impl/review-fusion/bin/strehl-r2.exe'
PROD = 'C:/strehl-scratch/frontier/caps/stack-1796903300319-8919'
BFLY = 'D:/StrehlCaptures/stack-1796648455445-2293'
runs = [
    ('p1-off-cpu', PROD, ['STREHL_GPU_FOLD=off'], True),
    ('p1-wander-cpu', PROD, ['STREHL_GPU_FOLD=off', 'STREHL_PLANE_LEVEL=wander'], True),
    ('p1-wander-gpu', PROD, ['STREHL_PLANE_LEVEL=wander'], False),
]
for lo, hi in ((0, 3), (48, 51), (95, 98)):
    runs.append(('eu-bfly-%d-%d' % (lo, hi), BFLY, ['STREHL_GPU_FOLD=off', 'STREHL_FUSION=matched',
                                                     'STREHL_OPTICAL_RESTORE=off',
                                                     'STREHL_FRAME_PARITY=%d-%d' % (lo, hi)], True))
for tag, cap, env, nolock in runs:
    rc = subprocess.run([sys.executable, '-I', R] + (['--nolock'] if nolock else []) + [tag, CLI, cap] + env).returncode
    print('done', tag, rc, flush=True)
