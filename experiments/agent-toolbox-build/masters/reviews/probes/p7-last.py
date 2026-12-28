"""A colour that is off; 60 px at twelve places a window in light that differs; a base switch that run.json lacks."""
from common import *
import importlib; fool = importlib.import_module('p2-fool')
d = R / 'out/look'; src = pathlib.Path(N).parent; j = json.loads((src / 'run.json').read_text('utf-8')); j['switches'].pop('STREHL_ALIGN_TILES'); (d / 'run.json').write_text(json.dumps(j)); (d / 'master.tiff.made.toml').write_text((src / 'master.tiff.made.toml').read_text('utf-8'), 'utf-8'); q = first_look(d); print('run.json lacks STREHL_ALIGN_TILES, which every render sets:', q.sound, q.wrong, q.unknown, flush=True)
for n in WIN:
    w = opened(n); G = {p.stem.split('N-')[1].replace('_', ' ', 1): np.load(p) for p in sorted((R / 'out').glob(f'{n}-N-with*.npy'))}; G = {k: G[k] for k in sorted(G, key=lambda k: k != 'with all')}; a, c = L.cut(N, w), L.cut(C, w); one = G['without STREHL_PYRAMID_ONE_EXPOSURE']; at = L._inside(w)
    print(n, 'inside', [(s.start, s.stop) for s in at], 'red off by', {x: fool.ask(a * np.float32([1 + x / 100, 1, 1]), w, G).kind for x in (1, 1.5, 2, 3)}, 'blue', {x: fool.ask(a * np.float32([1, 1, 1 + x / 100]), w, G).kind for x in (1, 2, 3)}, flush=True)
    r = np.random.default_rng(9); got = {}
    for s in (120, 60):
        for what, o in (('cure', c), ('no one-exposure', one)):
            dd = cv2.blur(np.abs(o - a).max(2), (s, s)); seen = 0
            for _ in range(8):
                while True:
                    y, x = int(r.integers(at[0].start, at[0].stop - s)), int(r.integers(at[1].start, at[1].stop - s))
                    if dd[y + s // 2, x + s // 2] > np.median(dd): break
                m = a.copy(); m[y:y + s, x:x + s] = o[y:y + s, x:x + s]; seen += fool.ask(m, w, G).holds is not True
            got[f'{what} {s} px'] = f'{seen} of 8 seen'
    print('  ', got, flush=True)
