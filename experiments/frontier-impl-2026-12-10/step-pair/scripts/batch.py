"""Lane step-pair: the renders, one at a time through render.py, smallest arm first.

    python -I batch.py [tag ...]          (default: every spec below, in order)

The root's amended memory rule for this lane (2026-12-16, 05:58), the parts enforced here:
- arms go in order of size (RAW files in the arm); before a render of an arm as large as or larger than the last one,
  the last render must have left at least 12 GB available at its worst; otherwise the batch stops there;
- before each render the idle probe (C:/strehl-scratch/impl/root/idle.ps1) is read; with the owner back (idle_s under
  300) a render starts only if the last render's lowest available memory stayed above 15 GB, else the batch waits
  (polling every 60 s);
- a render the watchdog stopped (render.py exit 3) is recorded and not retried; the batch stops.
Every render reads the c16 package's CLI in place. Arms are plan-form folders built by arm.py (hard links) in
C:/strehl-scratch/impl/step-pair/arms. Arm words: product (as installed); -off STREHL_OPTICAL_RESTORE=off; -fit F1's
fitted cutoffs and target given to every arm; -clipbase / -clipfused STREHL_RESTORE_CLIP forced (diagnostics).
"""
import pathlib
import re
import subprocess
import sys
import time

EXE = r'C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe'
ARMS = pathlib.Path('C:/strehl-scratch/impl/step-pair/arms')
HERE = pathlib.Path(__file__).resolve().parent
LOG = pathlib.Path('C:/strehl-scratch/impl/step-pair/render/batch.log')
OFF = ['STREHL_OPTICAL_RESTORE=off']
FIT = ['STREHL_OPTICAL_RESTORE_CUTOFF=0.646,0.724,0.833', 'STREHL_OPTICAL_RESTORE_SIGMA=0.61']
SIZE = {'F1k4': 128, 'F2k4': 128, 'F1k3': 128, 'F2k3': 128, 'F1k2': 248, 'F2k2': 248, 'C1g2': 248, 'C1': 328,
        'F1': 368, 'F2': 368}


def spec(arm, word, envs):
    return (arm + word, arm, envs)


SPECS = ([spec(a, '', []) for a in ['F1k4', 'F2k4', 'F1k3', 'F2k3', 'F1k2', 'F2k2', 'C1g2', 'C1', 'F1', 'F2']]
         + [spec(a, '-off', OFF) for a in ['F1k4', 'F2k4', 'F1k3', 'F2k3', 'F1k2', 'F2k2', 'C1g2', 'C1', 'F1',
                                           'F2']]
         + [spec('F2', '-clipfused', ['STREHL_RESTORE_CLIP=fused']), spec('F1', '-clipbase', ['STREHL_RESTORE_CLIP=base']),
            spec('C1', '-clipbase', ['STREHL_RESTORE_CLIP=base'])]
         + [spec(a, '-fit', FIT) for a in ['F2k3', 'F2k4', 'F1k3', 'F1k4', 'C1', 'F1', 'F2']])


def say(s):
    print(s, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%H:%M:%S ') + s + '\n')


def idle_s():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    return int(m.group(1).replace(',', '')) if m else 0


only = set(sys.argv[1:])
LOG.parent.mkdir(parents=True, exist_ok=True)
last_lowest, last_size = None, 0
for tag, arm, envs in SPECS:
    if only and tag not in only:
        continue
    size = SIZE[arm]
    if last_lowest is not None and size >= last_size and last_lowest < 12:
        say('STOP before %s (%d RAWs): the last render left %.1f GB at its worst, under 12' % (tag, size, last_lowest))
        break
    while True:
        i = idle_s()
        if i >= 300 or last_lowest is None or last_lowest > 15:
            break
        say('owner back (idle_s %d) and the last render left %.1f GB; waiting' % (i, last_lowest))
        time.sleep(60)
    r = subprocess.run([sys.executable, '-I', str(HERE / 'render.py'), tag, EXE, str(ARMS / arm)] + envs,
                       capture_output=True, text=True)
    line = (r.stdout.strip().splitlines() or [''])[-1]
    say('%s exit %d idle_s %d | %s' % (tag, r.returncode, i, line))
    m = re.search(r'lowest-available-gb ([\d.]+)', line)
    last_lowest = float(m.group(1)) if m else 0.0
    last_size = size
    if r.returncode == 3:
        say('STOP: %s was stopped by the watchdog; not retried' % tag)
        break
