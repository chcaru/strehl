"""Hand-over lane batch: renders each capture under STREHL_HIGHLIGHT_HANDOVER=site and =window with the
same build (H_CLI), the plan journal off (so every render measures the hand-over: the first render's cost)
and the fold trace on. Per capture an untimed warm-up render first fills the shared alignment cache.
Timed pairs alternate the order of the arms. Each line printed is one finished render.

  H_CLI=<strehl.exe> python batch.py
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = 'D:/StrehlCaptures/stack-1796854665711-8919'   # 1.6 s overexposed, 16 planes (triggers)
E1 = 'D:/StrehlCaptures/stack-1796817766087-6379'  # E1, 16 planes
M1 = 'D:/StrehlCaptures/stack-1796815577662-6379'  # M1, 31 planes
T = 'D:/StrehlCaptures/stack-1796648455445-2293'   # 99 planes, typical
COMMON = ['STREHL_FOLD_TRACE=1', 'STREHL_HIGHLIGHT_PLAN_JOURNAL=off']
CPU = ['STREHL_GPU_FOLD=off']
RUNS = [
    ('b-warm', B, ['STREHL_HIGHLIGHT_HANDOVER=window']),
    ('b-site-gpu', B, ['STREHL_HIGHLIGHT_HANDOVER=site']),
    ('b-win-gpu', B, ['STREHL_HIGHLIGHT_HANDOVER=window']),
    ('b-win-cpu', B, ['STREHL_HIGHLIGHT_HANDOVER=window'] + CPU),
    ('b-site-cpu', B, ['STREHL_HIGHLIGHT_HANDOVER=site'] + CPU),
    ('t-warm', T, ['STREHL_HIGHLIGHT_HANDOVER=window']),
    ('t-site-gpu', T, ['STREHL_HIGHLIGHT_HANDOVER=site']),
    ('t-win-gpu', T, ['STREHL_HIGHLIGHT_HANDOVER=window']),
    ('t-win-cpu', T, ['STREHL_HIGHLIGHT_HANDOVER=window'] + CPU),
    ('t-site-cpu', T, ['STREHL_HIGHLIGHT_HANDOVER=site'] + CPU),
    ('e1-site', E1, ['STREHL_HIGHLIGHT_HANDOVER=site']),
    ('e1-win', E1, ['STREHL_HIGHLIGHT_HANDOVER=window']),
    ('m1-site', M1, ['STREHL_HIGHLIGHT_HANDOVER=site']),
    ('m1-win', M1, ['STREHL_HIGHLIGHT_HANDOVER=window']),
]
only = set(sys.argv[1:])
for tag, cap, env in RUNS:
    if only and tag not in only:
        continue
    p = subprocess.run([sys.executable, os.path.join(HERE, 'render.py'), tag, cap, '--master'] + COMMON + env,
                       capture_output=True, text=True)
    print((p.stdout.strip().splitlines() or ['?'])[-1], 'rc', p.returncode, flush=True)
