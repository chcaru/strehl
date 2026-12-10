"""Census lane: render each stack with the current build under the desktop's settings, then develop it the
way the desktop opens it (default recipe plus the seeded ground key; strehl-edit's ground-key-review example,
which exports key-on.tiff = the desktop's default export as a 16-bit sRGB TIFF, and key-off.tiff).

  python batch.py tag=capture [tag=capture ...]

Outputs in C:/strehl-scratch/frontier/census/out/<tag>/: log.txt, master.tiff (BT.709 linear float),
result.tiff (the engine photograph), result.depth.tif, key-on.tiff, key-off.tiff, develop.log.
Skips a tag whose sha256.txt exists.
"""
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/census')
GK = SCRATCH / 'bin' / 'ground-key-review.exe'
CLI = 'C:/strehl-scratch/frontier/bin/strehl.exe'

for arg in sys.argv[1:]:
    tag, capture = arg.split('=', 1)
    out = SCRATCH / 'out' / tag
    if not (out / 'sha256.txt').exists():
        t0 = time.time()
        p = subprocess.run([sys.executable, str(HERE / 'render.py'), tag, capture, '--master',
                            'STREHL_HIGHLIGHT_PLAN_JOURNAL=off'], capture_output=True, text=True)
        print(time.strftime('%H:%M:%S'), tag, 'render', p.stdout.strip()[-300:], p.stderr.strip()[-300:],
              '%.0f s' % (time.time() - t0), flush=True)
    master = out / 'master.tiff'
    if master.exists() and not (out / 'key-on.tiff').exists() and not (out / 'dev.tiff').exists():
        t0 = time.time()
        p = subprocess.run([str(GK), str(master), str(out)], capture_output=True, text=True)
        (out / 'develop.log').write_text(p.stdout + '\n---stderr---\n' + p.stderr)
        if not (out / 'key-on.tiff').exists():
            q = subprocess.run([CLI, 'develop', str(master), '--out', str(out / 'dev.tiff')], capture_output=True, text=True)
            with open(out / 'develop.log', 'a') as f:
                f.write('\n--- no ground key; plain develop ---\n' + q.stdout[-2000:] + q.stderr[-2000:])
        print(time.strftime('%H:%M:%S'), tag, 'develop', 'key-on' if (out / 'key-on.tiff').exists() else 'plain',
              '%.0f s' % (time.time() - t0), flush=True)
