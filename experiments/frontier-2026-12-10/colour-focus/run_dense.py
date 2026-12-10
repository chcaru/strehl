"""Colour-focus lane: measure a dense stack that the rig lane captured in chunks.

  python run_dense.py <tag> <every> [workers]

Reads C:/strehl-scratch/frontier/rig/captures.json for rows with the tag (each a capture folder with
``chunk`` i of ``chunks``), runs measure_rgb.py on each chunk as it appears into
C:/strehl-scratch/frontier/colour-focus/m/<tag>-c<i>, and stops when every chunk is measured.
analyse_rgb.py takes the chunk folders comma-separated. The capture folders are read only.
"""
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
CAPTURES = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')
OUT = pathlib.Path('C:/strehl-scratch/frontier/colour-focus/m')

tag, every = sys.argv[1], sys.argv[2]
workers = sys.argv[3] if len(sys.argv) > 3 else '2'
done = set()
t0 = time.time()
while True:
    try:
        J = json.load(open(CAPTURES))
    except (json.JSONDecodeError, OSError):
        time.sleep(5)
        continue
    caps = J if isinstance(J, list) else J.get('captures', [])
    rows = [c for c in caps if isinstance(c, dict) and c.get('tag') == tag]
    total = rows[0].get('chunks') if rows else None
    for c in sorted(rows, key=lambda r: r.get('chunk', 0)):
        i = c.get('chunk', 1)
        if i in done:
            continue
        out = OUT / ('%s-c%d' % (tag, i))
        with open(str(out) + '.log', 'w') as log:
            rc = subprocess.run([sys.executable, str(HERE / 'measure_rgb.py'), c['folder'], str(out), '--every', every, '--workers', workers],
                                stdout=log, stderr=subprocess.STDOUT).returncode
        print('%s chunk %d of %s: %s exit %d (%.0f s)' % (tag, i, total, c['folder'], rc, time.time() - t0), flush=True)
        done.add(i)
    if total and len(done) >= total:
        break
    if time.time() - t0 > 3 * 3600:
        print('gave up waiting for chunks', sorted(done), 'of', total, flush=True)
        break
    time.sleep(20)
print('done', tag, sorted(done), flush=True)
