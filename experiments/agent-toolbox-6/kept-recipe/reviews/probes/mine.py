"""My own probes: python -B mine.py make | hold. split: the same light and mask in several layers by brightness, so that no tile spans a wide range."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import hashlib, json, pathlib, shutil
import numpy as np, tifffile
G = pathlib.Path('G:/strehl-work/tb-review-kept-recipe/probe')
sys.path.insert(1, 'C:/strehl-scratch/impl/wt/tb-review-kept-recipe/scripts')
from bench.history import _write_layer
Y, X, SIDE = 2816, 6528, 2048
ON = next(pathlib.Path('G:/strehl-work/qf-scarabglints/whole/green-scarab').glob('hand-*/master.tiff'))
CURE = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff')
words = lambda: tifffile.TiffFile(CURE).pages[0].tags['ImageDescription'].value
save = lambda n, v: ((G / n).unlink(missing_ok=True), tifffile.imwrite(G / n, v, photometric='rgb', description=words(), metadata=None, rowsperstrip=256))
if sys.argv[1] == 'make':
    on = np.array(tifffile.memmap(ON, mode='r')[Y:Y + SIDE, X:X + SIDE], np.float32); m = np.load(G / 'mask.npy')
    top = np.abs(on).max(2)
    for name, edges in {'split2': [.25], 'split3': [.02, .5]}.items():
        f = G / name; shutil.rmtree(f, ignore_errors=True); (f / 'data').mkdir(parents=True); layers = []
        which = np.digitize(top, edges)
        for k in range(len(edges) + 1):
            part = np.where(which == k, m, 0).astype(np.float32)
            _write_layer(f / 'part', on, part, (0, 0), (SIDE, SIDE), 0, 'before')
            of = hashlib.sha256((f / 'part').read_bytes()).hexdigest(); (f / 'part').rename(f / 'data' / of)
            layers.append({'id': str(k + 1), 'name': f'part {k}', 'sha256': of, 'curve': 'before', 'strength': 1.0, 'marks': ['mixed'], 'owed': ['a trial']})
        (f / 'settings.json').write_text(json.dumps({'version': 3, 'layers': layers}), 'utf-8')
        print(name, sum(p.stat().st_size for p in (f / 'data').iterdir()), 'bytes')
    save('on.tiff', on)                                             # another master, for the plant "the layer on another merge"
    q = np.array(tifffile.memmap(CURE, mode='r')[1024:1024 + SIDE, 1024:1024 + SIDE], np.float32); save('elsewhere.tiff', q)
else:
    read = lambda n: tifffile.imread(G / n).astype(np.int32); was = read('given/python.tif'); inside = np.load(G / 'mask.npy') > 0
    for n in ('kept', 'split2', 'split3'):
        d = np.abs(read(f'given/{n}.tif') - was).max(2)
        print(f'{n:8} most under the mask {d[inside].max()}, 99 % {np.quantile(d[inside], .99):.1f}, px over 16: {int((d[inside] > 16).sum())}, outside {d[~inside].max()}')
