"""My controls of the call. (1) The real grid (as is less `without`) of 60 places of the chosen picture, laid over lit places by lot of the newer one, whole and a tenth. (2) Plants of small patches. (3) Real fine detail at the finest scale: finished pictures made half as large, where no grid can live."""
from base import *
rng = np.random.default_rng(909); c = json.load(open(R / 'out/counts.json'))['chosen']; a, b = pic(CH), pic(NEW); H, W = b.shape[:2]; lum = lambda v: (np.asarray(v, np.float32) / 65535) ** 1.1; code = lambda v: np.uint16(np.clip(v, 0, 1) ** (1 / 1.1) * 65535 + .5)
def lots(n, beside=False):
    out = []
    while len(out) < n:
        x, y = (int(rng.integers(100, q - 100)) // 8 * 8 for q in (W, H)); v = lum(b[y - 48:y + 48, x - 48:x + 48]); L = v.max(2)[36:60, 36:60]
        if L.min() < .05 or stripes(code(v)).count: continue
        if beside and not (v.max(2)[24:72, 24:72].max() > .85 and L.mean() < .6): continue
        out.append(v)
    return out
hit = lambda v, r=12: any(abs(q['x'] - 48) <= r and abs(q['y'] - 48) <= r for q in stripes(code(v)).cells)
p = [c['places'][i] for i in rng.permutation(len(c['places']))[:60]]; got = {1.: 0, .5: 0, .1: 0}; base = lots(60)
for q, v in zip(p, base):
    s = lum(a[q['y'] - 48:q['y'] + 48, q['x'] - 48:q['x'] + 48])
    if s.shape != v.shape: continue
    g = (s - T.without(s)) / np.maximum(cv2.GaussianBlur(s, (0, 0), 4), .02); w = np.zeros((96, 96, 1), np.float32); w[34:62, 34:62] = 1
    dx, dy = q['x'] % 2, q['y'] % 2
    for k in got: got[k] += hit(v * (1 + k * w * g))
print('the real grid of 60 places laid over other skin: found', got, flush=True)
for beside in (False, True):
    base = lots(60, beside)
    for n in (8, 12, 16, 24):
        row = {}
        for s in (.0035, .035, .08):
            k = 0
            for i, v in enumerate(base): u = v.copy(); z = np.s_[48 - n // 2:48 + n // 2, 48 - n // 2:48 + n // 2]; u[z] *= (1 + s * T._turned(i % 2, (96, 96))[z])[..., None]; k += hit(u)
            row[f'{s:.2%}'] = k
        print('beside a glint' if beside else 'anywhere lit', f'patch {n} px, of 60:', row, flush=True)
for n, f in (('scarab newer', NEW), ('scarab chosen', CH), ('beetle chosen', BCH)):
    v = pic(f); h = np.empty((len(v) // 2, v.shape[1] // 2, 3), np.uint16)
    for y in range(0, len(h), 256): z = np.float32(v[2 * y:2 * min(y + 256, len(h)), :2 * h.shape[1]]); h[y:y + 256] = (z[::2, ::2] + z[1::2, ::2] + z[::2, 1::2] + z[1::2, 1::2]) / 4
    s = stripes(h); print(n, 'half as large:', s.count, 'cells of', s.looked, f'{s.share:.4%}', 'chance', s.chance, [(q['x'], q['y'], q['kind'], q['strength']) for q in s.places[:4]], flush=True)
