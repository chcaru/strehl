"""Latency, the device against the processor, the zoom question and the handles read backwards.
Times are for orientation: the PC is shared.     python make-numbers.py [device]"""
from common import *
import looks, time
s = Session(EXE); open_subject(s, 'jewel')
look = looks.shown(looks.opened)
VIEW, CROP = dict(rect=[400, 200, 2000, 1200], zoom=2), dict(rect=[4200, 1700, 4600, 2100])
s.run(look, 'jewel', **VIEW)
def times(label, n=30, **k):
    ms = []
    for i in range(n):
        q = {a: (v(i) if callable(v) else v) for a, v in k.items()}
        s.run(look, 'jewel', **q); ms.append([s.last['whole_ms'], s.last['write_ms'], s.last['run_ms'], s.last['device'].get('device_ms', 0)])
    m = np.median(ms, 0)
    print(f'{label:58} whole {m[0]:6.1f} ms (typing it out {m[1]:.1f}, running {m[2]:.1f}' + (f', of it on the card {m[3]:.2f})' if m[3] else ')'))
arms = [('processor', {})] + ([('device', dict(device=True))] if 'device' in sys.argv else [])
for name, d in arms:
    times(f'{name}: 1600 x 1000 view, nothing kept', fresh=True, **VIEW, **d)
    times(f'{name}: 1600 x 1000 view, a handle turned', even=lambda i: 0.4 + i * 0.005, **VIEW, **d)
    times(f'{name}: 400 x 400 crop at full size, nothing kept', fresh=True, **CROP, **d)
    times(f'{name}: 400 x 400 crop, the same question again', **CROP, **d)
if len(arms) > 1:
    for k in (VIEW, CROP):
        a, b = s.run(look, 'jewel', **k), s.run(look, 'jewel', device=True, **k)
        print(f'device against processor: greatest gap {np.abs(a - b).max():.2e} of 1, places over 1/255: {(np.abs(a - b).max(2) > 1 / 255).mean():.2e}; {s.last["device"]}')
if len(arms) > 1:
    import folds
    for size in (128, 512):
        folds.open_planes(s, 'p', 0, [300, 600, 300 + size, 600 + size])
        v = {}
        for name, d in arms:
            for turn in ('first', 'again'):
                v[name] = s.run(lambda w: folds.all_sites(w, folds.in_stops), planes='p', fresh=True, **d)
                print(f'{name}: the whole fold in stops, 131 planes of {size} x {size} merge places, {turn}: {s.last["whole_ms"]:.0f} ms, {s.last["device"]}')
        a, b = [np.log2(np.maximum(x, 0) + folds.FLOOR) for x in v.values()]
        print(f'  device against processor: 99.9 % of values within {np.percentile(np.abs(a - b), 99.9):.4f} stops, greatest {np.abs(a - b).max():.3f}')
t = time.perf_counter(); q = Session(EXE); q.open('x', MASTERS['jewel'], levels=7); print(f'a new process that opens the master: {time.perf_counter() - t:.2f} s'); q.close()

print('\nTiles and wholes: the same places asked for alone and inside a larger rectangle')
a = s.run(look, 'jewel', rect=[4200, 1700, 4600, 2100], fresh=True); b = s.run(look, 'jewel', rect=[4000, 1500, 5000, 2500], fresh=True)[200:600, 200:600]
print('  values that differ:', int((a != b).sum()), 'of', a.size)

print('\nZoom: a view at a small size against the full-size picture shrunk (codes of 255)')
R0 = [2560, 1024, 6656, 5120]
for name, l in (('today', looks.today), ('opened', look)):
    full = tiles(s, l, 'jewel', R0)
    lin = np.where(full <= .04045, full / 12.92, ((full + .055) / 1.055) ** 2.4)
    for z in (2, 3):
        box = lin.reshape(4096 >> z, 1 << z, 4096 >> z, 1 << z, 3).mean((1, 3))
        want = np.where(box <= .0031308, box * 12.92, 1.055 * box ** (1 / 2.4) - .055)
        for over in (0, 1, 2):
            v = s.run(l, 'jewel', rect=[c >> (z - over) for c in R0], zoom=z - over)
            vl = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
            n = 4096 >> z; vl = vl.reshape(n, 1 << over, n, 1 << over, 3).mean((1, 3))
            got = np.where(vl <= .0031308, vl * 12.92, 1.055 * vl ** (1 / 2.4) - .055)
            e = np.abs(got - want) * 255
            print(f'  {name:7} 1/{1 << z} size, read {1 << over} x finer: mean gap {e.mean():.2f}, 99 % under {np.percentile(e, 99):.1f}')

print('\nBackwards: how many codes each handle moves the mean of 40 x 40 places, for a tenth of its range')
START = dict(even=0.5, crisp=1.0, glint=0.5, level=0.05, top=0.9)
STEP = dict(even=0.1, crisp=0.2, glint=0.1, level=0.005, top=0.1)
for place, (x, y) in dict(skin=(3300, 700), mirror=(4080, 2040), puncture=(6220, 3480), antenna=(8200, 2100)).items():
    r = [x, y, x + 40, y + 40]
    base = s.run(look, 'jewel', rect=r).mean()
    print(f'  {place:9}' + '  '.join(f"{k} {255 * (s.run(look, 'jewel', rect=r, **{k: START[k] + STEP[k]}).mean() - base):+.1f}" for k in START))
s.close()
