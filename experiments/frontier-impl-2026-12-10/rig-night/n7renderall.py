"""Lane rig, night 7: render F1, C1, F2 and P one after another with n7render.py (installed strehl-cli, the desktop's
render environment, a fresh cache seeded from the owner's store as found, the master kept, a 30 GB available-memory
floor), and sample the lowest available memory during each render. One line per render."""
import os
import subprocess
import sys
import threading
import time

CLI = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'strehl-cli.exe')
STORE = 'C:/strehl-scratch/impl/rig-night7/render/store'
CAPS = 'C:/strehl-scratch/impl/rig/caps/night7/'
ARMS = [('F1', 'stack-1797418181422-52011'), ('C1', 'stack-1797419796505-52011'),
        ('F2', 'stack-1797422515933-52011'), ('P', 'stack-1797424137435-52011')]
# Night 7, after the survey arms failed as captured ("the in-focus solve is singular": each highlight group read as
# its own plane): TAG=FOLDER arguments render those folders instead (the arms built by n7_arm.py).
if len(sys.argv) > 1:
    CAPS = ''
    ARMS = [tuple(a.split('=', 1)) for a in sys.argv[1:]]


def avail_gb():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "[int]((Get-Counter '\\Memory\\Available KBytes').CounterSamples[0].CookedValue)"],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip()) / 1024 / 1024
    except ValueError:
        return float('nan')


for tag, folder in ARMS:
    low = [avail_gb()]
    done = [False]

    def sample():
        while not done[0]:
            low.append(avail_gb())
            time.sleep(10)
    th = threading.Thread(target=sample, daemon=True)
    th.start()
    t0 = time.time()
    p = subprocess.run([sys.executable, 'n7render.py', tag, CLI, CAPS + folder, 'STORE_IN=%s/optical-cutoffs.json' % STORE,
                        'CHOICES_IN=%s/optical-restore-choices.json' % STORE, 'KEEP_MASTER=1', 'MIN_FREE=30'],
                       capture_output=True, text=True)
    done[0] = True
    print(time.strftime('%H:%M:%S'), tag, 'exit', p.returncode, 'wall %.0f s' % (time.time() - t0),
          'available GB before %.1f lowest %.1f' % (low[0], min(low)), (p.stdout.strip().splitlines() or [''])[-1][:200],
          flush=True)
