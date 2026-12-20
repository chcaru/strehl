"""qf-step34: crops of the owner's Web and HDR exports of the three given-cutoff arms.

    python -I export-crops.py <scratch> <crops dir>

Finds the AVIF files each export session added under <scratch>/runs/<arm>-giv (or <scratch>/desk/w-<arm>/out),
decodes each once to PQ codes (rv.py `cache`, into <scratch>/look), tells Web (long edge 2546) from HDR (the
master's size) by its decoded size, and writes side-by-side crops (step 17 | step 34 | step 68) through rv.py T1
at the master places scaled by 2546 / 9504 for the Web files. Sizes stay at or under 384 px.
"""
import pathlib
import subprocess
import sys

import numpy as np

scratch, crops = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
rv = str(pathlib.Path(__file__).with_name('rv.py'))
look = scratch / 'look'
look.mkdir(exist_ok=True)
ARMS = ('s17', 's34', 's68')
PLACES = {'club-a': (1500, 1450), 'club-b': (2112, 1472), 'edge-p99': (2048, 4096), 'edge-p90': (2432, 4224),
          'smooth': (7168, 1792)}

found = {}
for arm in ARMS:
    files = sorted(set((scratch / 'runs' / (arm + '-giv')).glob('*.avif')) |
                   set((scratch / 'desk' / ('w-' + arm) / 'out').rglob('*.avif')))
    for f in files:
        npy = look / ('%s-%s.npy' % (arm, f.stem))
        if not npy.exists():
            r = subprocess.run([sys.executable, '-I', rv, 'cache', str(f), str(npy)], capture_output=True, text=True)
            print(r.stdout.strip(), r.stderr.strip()[-300:], 'exit', r.returncode)
        shape = np.load(npy, mmap_mode='r').shape
        kind = 'web' if max(shape[:2]) == 2546 else 'hdr' if max(shape[:2]) == 9504 else None
        print(arm, f.name, shape, kind)
        if kind:
            found[(arm, kind)] = npy

for kind, scale, size, zoom in (('web', 2546 / 9504, 160, 2), ('hdr', 1.0, 384, 1)):
    if not all((a, kind) in found for a in ARMS):
        print('missing', kind, [a for a in ARMS if (a, kind) not in found])
        continue
    for name, (x, y) in PLACES.items():
        cx, cy = int(round(x * scale)), int(round(y * scale))
        out = crops / ('%s-%s-x%d-y%d-s%d-T1z%d.png' % (kind, name, cx, cy, size, zoom))
        r = subprocess.run([sys.executable, '-I', rv, 'crop', str(out), 'T1', str(cx), str(cy), str(size), str(zoom)]
                           + [str(found[(a, kind)]) for a in ARMS], capture_output=True, text=True)
        print(r.stdout.strip(), r.stderr.strip()[-300:], 'exit', r.returncode)
