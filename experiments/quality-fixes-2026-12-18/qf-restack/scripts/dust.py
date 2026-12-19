"""qf-restack: the dragonfly's coloured cluster under the shipped heal tool (the recipe's `heals`, as
strehl-edit `Heal` writes them: center, radius per axis and source_offset, all normalised to the picture's
width and height; neighbourhood.rs clones the source disc, scaled per channel to match the ring 1.05-1.35
radii around the spot, feathered over the outer 0.3 of the radius). Writes one scratch recipe per arm from a
scratch copy of the published dragonfly recipe and exports each with candidate 20's package at the owner's HDR
preset as it stands (quality 100, speed 2, Rec.2020 PQ, full size). No GPU lock: no fold is rendered; each
export waits for the owner away (idle_s >= 300, wow = 0) and 12 GB available.

    python -I dust.py
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import time

import psutil

EXE = r'C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe'
MASTER = r'C:\strehl-scratch\impl\restack\dragonfly\master.tiff'
BASE = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\recipes\dfly.strehl-edits.json')
OUT = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\dust')
W, H = 9504, 6336
# The cluster's footprint in the re-stacked master (colour-swing map): x 5770-5785, y 2749-2782, two parts.
ARMS = {
    'nospot': [],
    'one-right': [((5777.5, 2765.5), (11, 24), (24, 0))],
    'one-left': [((5777.5, 2765.5), (11, 24), (-24, 0))],
    'one-up': [((5777.5, 2765.5), (11, 24), (0, -50))],
    'two-right': [((5777.5, 2758.5), (11, 13.5), (22, 0)), ((5777.5, 2776.5), (9.5, 8), (20, 0))],
    # A second round, after looking at the first: sources up-right and down-right, and a tighter spot.
    'one-upright': [((5777.5, 2765.5), (11, 24), (18, -14))],
    'one-downright': [((5777.5, 2765.5), (11, 24), (26, 20))],
    'tight-right': [((5777.5, 2765.5), (9, 21), (22, 0))],
    # Third: the tight spot moved up 2 px and 2 px taller, to take the cluster's top pixels (y 2742-2749) too.
    'tight-right2': [((5777.5, 2763.5), (9, 23), (22, 0))],
}


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


base = json.loads(BASE.read_text(encoding='utf-8'))
for name, heals in ARMS.items():
    r = dict(base)
    if heals:
        r['heals'] = [{'center': [cx / W, cy / H], 'radius': [rx / W, ry / H],
                       'source_offset': [ox / W, oy / H]} for (cx, cy), (rx, ry), (ox, oy) in heals]
    rp = OUT / ('dfly-%s.strehl-edits.json' % name)
    rp.write_text(json.dumps(r, indent=2), encoding='utf-8')
    out = OUT / ('dfly-%s-HDR-c20.avif' % name)
    if out.exists():
        continue
    while True:
        i, w = idle()
        if i >= 300 and w == 0 and psutil.virtual_memory().available / 2 ** 30 >= 12:
            break
        print('waiting: idle_s %d wow %d' % (i, w), flush=True)
        time.sleep(60)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(OUT / 'local')
    p = subprocess.run([EXE, 'develop', MASTER, '--recipe', str(rp), '--hdr', '--color-space', 'rec2020',
                        '--quality', '100', '--speed', '2', '--out', str(out)], env=env, capture_output=True,
                       text=True)
    h = hashlib.sha256(out.read_bytes()).hexdigest() if out.exists() else None
    print('%s exit %d heals %s out %s sha256 %s %s' % (name, p.returncode, json.dumps(r.get('heals')), out.name, h,
                                                       p.stderr.strip()[-300:]), flush=True)
