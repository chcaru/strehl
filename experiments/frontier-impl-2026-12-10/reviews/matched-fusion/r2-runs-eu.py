"""Second review: F-A's mean e/u on single four-shot groups of the butterfly, default and exact assembly (CPU fold)."""
import subprocess
import sys

R = 'C:/strehl-scratch/impl/review-fusion/bin/render.py'
CLI = 'C:/strehl-scratch/impl/review-fusion/bin/strehl-r2.exe'
BFLY = 'D:/StrehlCaptures/stack-1796648455445-2293'
runs = []
for lo in (40, 44, 48, 52, 56):
    for asm in ('refused', 'exact'):
        if asm == 'refused' and lo == 48:
            continue  # rendered in r2-runs.py
        runs.append(('eu-bfly-%d-%d-%s' % (lo, lo + 3, asm),
                     ['STREHL_GPU_FOLD=off', 'STREHL_FUSION=matched', 'STREHL_OPTICAL_RESTORE=off',
                      'STREHL_FRAME_PARITY=%d-%d' % (lo, lo + 3), 'STREHL_PIXEL_SHIFT_ASSEMBLY=' + asm]))
for tag, env in runs:
    rc = subprocess.run([sys.executable, '-I', R, '--nolock', tag, CLI, BFLY] + env).returncode
    print('done', tag, rc, flush=True)
