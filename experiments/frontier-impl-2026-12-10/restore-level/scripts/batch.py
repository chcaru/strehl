"""Lane restore-level: renders one at a time through render.py (which enforces the rules), named on the command line.

    python -I batch.py <tag> [<tag> ...]

Each spec: tag -> (exe, arm, environment). Stops at the first refusal (exit 4) or watchdog stop (exit 3); nothing is
retried. Before each render it waits (up to 10 min, polling every 30 s) for available memory to return to 33 GB;
render.py itself refuses below 33 GB, with the owner at the PC, with quiet.flag present, or over 128 RAWs.
"""
import pathlib
import subprocess
import sys
import time

import psutil

BIN = pathlib.Path('C:/strehl-scratch/impl/restore-level/bin')
BASE = str(BIN / 'strehl-cli-base.exe')
LANE = str(BIN / 'strehl-cli-level.exe')
ARMS = pathlib.Path('C:/strehl-scratch/impl/restore-level/arms')
HERE = pathlib.Path(__file__).resolve().parent
LOG = pathlib.Path('C:/strehl-scratch/impl/restore-level/render/batch.log')
PLAN = ['STREHL_RESTORE_PLAN_LOG=1']
PASS = ['STREHL_RESTORE_CLIP=pass']
FUSED = ['STREHL_RESTORE_CLIP=fused']
OFF = ['STREHL_OPTICAL_RESTORE=off']


def spec(tag):
    # <arm>-<arm options>-<arm>: e.g. F2w1-step, F2w1-pass, F2w1-base (the base build, switch unset).
    arm, how = tag.rsplit('-', 1)
    # Given cutoffs and target: the full-band fits of the rig lane's night-7 masters (their logs).
    given = {
        'fit8': ['STREHL_OPTICAL_RESTORE_CUTOFF=0.599,0.672,0.773', 'STREHL_OPTICAL_RESTORE_SIGMA=0.67'],
        'fitF1': ['STREHL_OPTICAL_RESTORE_CUTOFF=0.646,0.724,0.833', 'STREHL_OPTICAL_RESTORE_SIGMA=0.61'],
        'fitC1': ['STREHL_OPTICAL_RESTORE_CUTOFF=0.556,0.624,0.718', 'STREHL_OPTICAL_RESTORE_SIGMA=0.69'],
        'fitP': ['STREHL_OPTICAL_RESTORE_CUTOFF=0.564,0.632,0.727', 'STREHL_OPTICAL_RESTORE_SIGMA=0.67'],
    }
    env = {'step': PLAN, 'pass': PLAN + PASS, 'fused': PLAN + FUSED, 'off': OFF, 'base': [],
           'lanebare': [], **{k: PLAN + v for k, v in given.items()}}[how]
    exe = BASE if how == 'base' else LANE
    return exe, ARMS / arm, env


def say(s):
    print(s, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + s + '\n')


for tag in sys.argv[1:]:
    exe, arm, envs = spec(tag)
    for _ in range(20):
        if psutil.virtual_memory().available / 2 ** 30 >= 33:
            break
        time.sleep(30)
    r = subprocess.run([sys.executable, '-I', str(HERE / 'render.py'), tag, exe, str(arm)] + envs,
                       capture_output=True, text=True)
    line = (r.stdout.strip().splitlines() or [''])[-1]
    say('%s exit %d | %s' % (tag, r.returncode, line))
    if r.returncode in (3, 4):
        say('STOP after %s' % tag)
        break
