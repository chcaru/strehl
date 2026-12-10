"""Optics lane: reduce tonight's dense through-focus chunks as the rig lane lists them.

  python dense_watch.py <out root> <until HH:MM> <tag> [<tag> ...]

Reads C:/strehl-scratch/frontier/rig/captures.json every 20 s. Every row with one of the tags that
has been moved to the rig lane's keep folder and is not yet reduced is handed to dense_reduce.py
(every third plane of the WHOLE stack: the phase inside a chunk follows from the chunk's first
position and the row's "stack": [start, end, step]). Output <out root>/<tag>/c<chunk>/. Ends when
every tag has all its chunks reduced, or at the time given. Only reads the captures.
"""
import json
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
CAPS = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')
EVERY = 3

out_root, until = pathlib.Path(sys.argv[1]), sys.argv[2]
tags = sys.argv[3:]
done = set()
while True:
    try:
        rows = json.loads(CAPS.read_text())['captures']
    except (OSError, ValueError):
        rows = []
    complete = True
    for tag in tags:
        mine = [r for r in rows if r.get('tag') == tag]
        n = mine[0].get('chunks') if mine else None
        if not mine or n is None or len([r for r in mine if (tag, r.get('chunk')) in done]) < n:
            complete = False
        for r in mine:
            key = (tag, r.get('chunk'))
            if key in done or not r.get('moved'):
                continue
            start, end, step = r['stack']
            g0 = round((r['positions'][0] - start) / step)
            phase = (-g0) % EVERY
            out = out_root / tag / ('c%d' % r['chunk'])
            t0 = time.time()
            p = subprocess.run([sys.executable, str(HERE / 'dense_reduce.py'), r['folder'], str(out), '--every', str(EVERY), '--phase', str(phase)],
                               capture_output=True, text=True)
            tail = (p.stdout.strip().splitlines() or [''])[-1]
            print('%s %s chunk %s of %s: %s (%.0f s, exit %d)' % (time.strftime('%H:%M:%S'), tag, r.get('chunk'), r.get('chunks'), tail, time.time() - t0, p.returncode), flush=True)
            if p.returncode != 0:
                print(p.stderr[-800:], flush=True)
            done.add(key)
            complete = False
    if complete:
        print('all chunks reduced', flush=True)
        break
    if time.strftime('%H:%M') >= until and time.strftime('%H') < '12':
        print('time is up; reduced so far:', sorted(done), flush=True)
        break
    time.sleep(20)
