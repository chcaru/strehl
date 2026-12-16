"""Review step-pair: the review's renders, one at a time through render.py (which enforces the rules).

    python -I batch.py [tag ...]

Stops at the first refusal (exit 4) or watchdog stop (exit 3); nothing is retried. Before each render it waits
(up to 10 min, polling every 30 s) for available memory to return to 33 GB after the last one; render.py itself
refuses below 33 GB, with the owner at the PC, with quiet.flag present, or for an arm over 128 RAWs.
"""
import pathlib
import subprocess
import sys
import time

import psutil

EXE = r'C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe'
ARMS = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/arms')
HERE = pathlib.Path(__file__).resolve().parent
LOG = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/render/batch.log')
OFF = ['STREHL_OPTICAL_RESTORE=off']
FIT = ['STREHL_OPTICAL_RESTORE_CUTOFF=0.646,0.724,0.833', 'STREHL_OPTICAL_RESTORE_SIGMA=0.61']
SPECS = [
    ('F1k3', 'F1k3', []),            # the lane's F1k3, re-rendered: its master hash was cf60d87c...
    ('F1k4-fit', 'F1k4', FIT),       # the lane's F1k4-fit, re-rendered: 8eda6b59...
    ('F1k4g2-fit', 'F1k4g2', FIT),   # step 32, groups on every second plane, same frames and restoration
    ('WF1-fit', 'WF1', FIT),         # window 24215..24375, step 8, groups every second plane
    ('WF2-fit', 'WF2', FIT),         # the same window of the null
    ('WC1-fit', 'WC1', FIT),         # window 24215..24371, step 12, groups on every plane
    ('WC1g2-fit', 'WC1g2', FIT),     # the same frames, groups on every second plane
    # second batch, restoration off (no Wiener, no target: what the fold alone keeps)
    ('WF1-off', 'WF1', OFF),
    ('WF1k4-off', 'WF1k4', OFF),     # the F1 window thinned to step 32 (planes 25, 29, ..., 45)
    ('WC1-off', 'WC1', OFF),
    ('WF2-off', 'WF2', OFF),
    ('WF1k4-fit', 'WF1k4', FIT),
    # third batch: a second step-12 capture in the same window, and a check of the windows' ends
    ('WP-off', 'WP', OFF),           # P's planes 17..30, base and 0.5 s groups only (armp.py)
    ('WF1s-off', 'WF1s', OFF),       # F1 planes 29..41 (24 247..24 343): ends 2 fine planes from the read tiles
]


def say(s):
    print(s, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + s + '\n')


only = set(sys.argv[1:])
for tag, arm, envs in SPECS:
    if only and tag not in only:
        continue
    for _ in range(20):
        if psutil.virtual_memory().available / 2 ** 30 >= 33:
            break
        time.sleep(30)
    r = subprocess.run([sys.executable, '-I', str(HERE / 'render.py'), tag, EXE, str(ARMS / arm)] + envs,
                       capture_output=True, text=True)
    line = (r.stdout.strip().splitlines() or [''])[-1]
    say('%s exit %d | %s' % (tag, r.returncode, line))
    if r.returncode in (3, 4):
        say('STOP after %s' % tag)
        break
