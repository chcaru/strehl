"""As a stranger: a plate with names, and slices, on a made picture, by the command line alone.  python -B stranger.py SRC SCRATCH"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json, os, pathlib, shutil, subprocess
import cv2, numpy as np, tifffile
SRC, T = (pathlib.Path(a).resolve() for a in sys.argv[1:3]); T = T / 'stranger'
shutil.rmtree(T, ignore_errors=True); (T / 'store').mkdir(parents=True)
ENV = {**os.environ, 'BENCH_STORE': str(T / 'store'), 'PYTHONIOENCODING': 'utf-8'}
def cli(*a):
    p = subprocess.run([sys.executable, '-B', str(SRC / 'scripts/studies.py'), *map(str, a)], capture_output=True, text=True, encoding='utf-8', env=ENV, cwd=SRC)
    print(f'$ studies.py {" ".join(map(str, a))[:150]}\n  ended {p.returncode}: {(p.stdout + p.stderr).strip()[:700]}\n')
rng = np.random.default_rng(1); y, x = np.mgrid[:1200, :900].astype(np.float32)
dome = np.sqrt(np.maximum(1 - ((x - 450) / 220) ** 2 - ((y - 600) / 400) ** 2, 0))
light = dome[..., None] * np.array([.2, .4, .1]) * rng.uniform(.5, 1.5, (1200, 900, 1))
PIC = T / 'moth.tif'; tifffile.imwrite(PIC, (np.clip(light, 0, 1) * 65535).astype(np.uint16), photometric='rgb')
with tifffile.TiffWriter(T / 'moth.depth.tif') as t:                    # as the merge leaves it: on its side
    t.write(np.rot90(cv2.resize(dome * 60, (75, 100), interpolation=cv2.INTER_AREA), -1).copy()); t.write(np.ones((75, 100), np.float32))
(T / 'places.json').write_text(json.dumps({'head': [450, 250], 'left_side': [280, 600], 'right side': [620, 600]}))
(T / 'wrong.json').write_text(json.dumps({'head': [250, 450, 3]}))
cli('labelled-plate', '--master', PIC); cli('labelled-plate', '--master', PIC, '--places', T / 'places.json', '--title', 'A moth', '--out', T / 'plate')
cli('labelled-plate', '--master', PIC, '--places', T / 'wrong.json')
cli('slices-by-height', '--master', PIC, '--depth', T / 'moth.depth.tif', '--out', T / 'slices'); cli('slices-by-height', '--master', PIC, '--depth', T / 'moth.depth.tif', '--turn', 0)
cli('pour-of-focus', '--planes', T)
cli('star-chart', '--master', PIC, '--starz', 5)
cli('star-char', '--master', PIC)
