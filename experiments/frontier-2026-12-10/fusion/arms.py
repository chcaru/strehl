"""Fusion lane: engine arms as even / odd half-stack masters, cropped at the lane's tiles.

  python arms.py <name> <capture> <tiles.json> <arm>=<env or --flag=value>,<...> [...]

Each arm is rendered twice (STREHL_FRAME_PARITY=even, odd), fold only (STREHL_OPTICAL_RESTORE=off), the green
crops saved as C:/strehl-scratch/frontier/fusion/crops/<name>/<arm>-even.npy / -odd.npy, the masters deleted.
Example arm: e1=--pyramid-exponent=1,--pyramid-sharpen=1.0
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/frontier/fusion')
CROP = 384
name, capture, tiles_path = sys.argv[1], sys.argv[2], sys.argv[3]
tiles = json.load(open(tiles_path))
out_dir = SCR / 'crops' / name
for spec in sys.argv[4:]:
    arm, rest = spec.split('=', 1)
    extra = rest.split(',')
    for par in ('even', 'odd'):
        tag = '%s-%s' % (arm, par)
        dst = out_dir / (tag + '.npy')
        if dst.exists():
            continue
        full = name + '-' + tag
        p = subprocess.run([sys.executable, str(HERE / 'render.py'), full, capture, '--master', 'STREHL_FRAME_PARITY=' + par,
                            'STREHL_OPTICAL_RESTORE=off', *extra], capture_output=True, text=True)
        print(p.stdout.strip()[-200:], p.stderr.strip()[-300:], flush=True)
        rdir = SCR / 'out' / full
        m = rdir / 'master.tiff'
        if p.returncode != 0 or not m.exists():
            print('FAILED', tag, flush=True)
            continue
        a = tifffile.memmap(str(m))
        stack = np.zeros((len(tiles), CROP, CROP, 3), np.float32)
        for n, (y0, x0) in enumerate(tiles):
            stack[n] = a[y0:y0 + CROP, x0:x0 + CROP, :3]
        del a
        np.save(str(dst) + '.part.npy', stack)
        pathlib.Path(str(dst) + '.part.npy').replace(dst)
        for f in ('master.tiff', 'result.tiff'):
            (rdir / f).unlink(missing_ok=True)
print('arms done', flush=True)
