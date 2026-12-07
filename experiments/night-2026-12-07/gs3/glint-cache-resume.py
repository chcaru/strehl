# python glint-cache-resume.py <stack> <index.json> <out> [member 1] [tier highlight]
"""Start or resume an interrupted improvement-opportunities-2026-12-05/analysis/glint-cache.py run (stopped to
keep another lane's timing window quiet): reopens <out>/cube.npy, keeps the frames <out>/meta.json
already lists, recomputes the last kept frame's luminance as the pair reference, and caches the rest
with the original's code path (same frame selection, same per-pair fit)."""
import importlib.util, json, pathlib, sys
import numpy as np, rawpy
from scipy import ndimage

AN = pathlib.Path(__file__).resolve().parents[2] / 'improvement-opportunities-2026-12-05' / 'analysis'
sys.path.insert(0, str(AN))
import raws  # noqa: E402
spec = importlib.util.spec_from_file_location('twin', AN / 'twin-register.py')
twin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(twin)

src = pathlib.Path(sys.argv[1])
rows = json.loads(pathlib.Path(sys.argv[2]).read_text())
out = pathlib.Path(sys.argv[3])
member = int(sys.argv[4]) if len(sys.argv) > 4 else 1
tier = sys.argv[5] if len(sys.argv) > 5 else 'highlight'
sel = sorted((r for r in rows if r['tier'] == tier and r['member'] == member), key=lambda r: (r['focus'], r['unix_ms']))
by_plane = {}
for r in sel:
    by_plane[r['plane']] = r
sel = sorted(by_plane.values(), key=lambda r: r['focus'])

out.mkdir(parents=True, exist_ok=True)
if (out / 'meta.json').exists() and (out / 'cube.npy').exists():
    meta = json.loads((out / 'meta.json').read_text())
    cube = np.load(out / 'cube.npy', mmap_mode='r+')
else:
    # a fresh start: the original's header, from the first frame
    arw = raws.restore(src / (sel[0]['name'] + '.straw'), out / 'tmp')
    with rawpy.imread(str(arw)) as raw:
        img = raw.raw_image_visible.copy()
        meta = {'frames': [], 'pairs': [], 'black': [float(b) for b in raw.black_level_per_channel],
                'pattern': raw.raw_pattern.copy().tolist(), 'colours': raw.color_desc.decode(),
                'shape': list(img.shape)}
    arw.unlink()
    cube = np.lib.format.open_memmap(out / 'cube.npy', mode='w+', dtype=np.uint16, shape=(len(sel),) + img.shape)
done = len(meta['frames'])
assert [f['name'] for f in meta['frames']] == [r['name'] for r in sel[:done]], 'meta does not match the selection'
assert cube.shape[0] == len(sel)
k = np.array([1, 2, 1], np.float32) / 4
black = meta['black']


def luma(img):
    lum = img.astype(np.float32) - black[0]
    return ndimage.convolve1d(ndimage.convolve1d(lum, k, axis=0, mode='nearest'), k, axis=1, mode='nearest')


prev = luma(np.asarray(cube[done - 1])) if done else None
print('resuming at frame', done, 'of', len(sel), flush=True)
for i in range(done, len(sel)):
    r = sel[i]
    arw = raws.restore(src / (r['name'] + '.straw'), out / 'tmp')
    with rawpy.imread(str(arw)) as raw:
        img = raw.raw_image_visible.copy()
    arw.unlink()
    cube[i] = img
    lum = luma(img)
    meta['frames'].append({'name': r['name'], 'focus': r['focus'], 'plane': r['plane'], 'unix_ms': r['unix_ms'],
                           'shutter': r['shutter']})
    if prev is not None:
        tiles = twin.pick_tiles(prev, 120)
        d = twin.measure(prev, lum, tiles)
        pts = np.array([(y + twin.T / 2, x + twin.T / 2) for y, x in tiles])
        fit, res = twin.fit_similarity(pts, d, lum.shape)
        fit['tiles'] = len(tiles)
        meta['pairs'].append(fit)
        print(i, r['focus'], {q: round(float(v), 3) for q, v in fit.items()}, flush=True)
    prev = lum
    (out / 'meta.json').write_text(json.dumps(meta))
cube.flush()
print('frames', len(sel))
