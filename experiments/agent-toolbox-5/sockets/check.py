"""check.py <out root> <table: patches/near.rs> : did each replaced function do what it says, and only that?
Reads the results of `measure.py try` (names below). Says OK or WRONG a line."""
import json, pathlib, re, sys
import numpy as np
root = pathlib.Path(sys.argv[1]); text = pathlib.Path(sys.argv[2]).read_text()
name = lambda a: root / f'try-{a}'
doc = json.loads((name('card') / 'fold.json').read_text()); sizes = doc['levels']; w0, h0 = doc['size']
def light(a):
    f = next(name(a).glob('light-*.f32')); return np.fromfile(f, '<f4').reshape(-1, h0, w0)
same = lambda a, b: light(a).tobytes() == light(b).tobytes()
def say(ok, what): print('OK   ' if ok else 'WRONG', what)
base = light('card')
say(same('card', 'proc'), 'nothing replaced: card and processor give the same bytes')
for a in ('whole-wasm', 'whole-dll', 'twin'): say(same(a, 'card'), f"{a}: the engine's own vote written out gives the engine's bytes")
for a in ('near-wasm', 'near-dll'): say(same(a, 'near-card'), f"{a}: the same bytes as the card with near.wgsl")
near = light('near-card'); d = np.abs(near - base).max(0) > 0
say(d.any(), f'near: the picture differs from today, at {100 * d.mean():.1f} % of the places')
words = np.array([int(x, 16) for x in re.findall(r'0x([0-9a-f]{8})', text)], '<u4')
gw, gh = sizes[5]; table = words.view(np.uint8)[:gw * gh].reshape(gh, gw).astype(np.float64)
def lead(k):
    w, h = sizes[k]; y, x = np.mgrid[:h, :w] * (2.0 ** k / 32); y0, x0 = y.astype(int), x.astype(int); ty, tx = y - y0, x - x0
    c = lambda i, j: table[np.minimum(i, gh - 1), np.minimum(j, gw - 1)]
    top = c(y0, x0) * (1 - tx) + c(y0, x0 + 1) * tx; low = c(y0 + 1, x0) * (1 - tx) + c(y0 + 1, x0 + 1) * tx
    return top * (1 - ty) + low * ty
far = {}
for a, folder in (('today', root / 'winner-base-proc'), ('near', name('near-wasm'))):
    for k in range(4):
        w, h = sizes[k]; won = np.fromfile(folder / f'winner-{k}.i32', '<i4').reshape(h, w)
        far[a, k] = 100 * ((np.abs(won - lead(k)) > 4.001) & (won >= 0)).mean()
print('      share of places whose leading plane is over 4 planes off the table, sizes 0 to 3: today',
      *(f'{far["today", k]:.1f}' for k in range(4)), '; near', *(f'{far["near", k]:.1f}' for k in range(4)))
say(far['near', 0] == far['near', 1] == 0 < min(far['today', 0], far['today', 1]), 'near: no far plane leads at sizes 0 and 1, where the rule acts')
say(abs(far['near', 2] - far['today', 2]) < 1e-9 and abs(far['near', 3] - far['today', 3]) < 1e-9, 'near: sizes 2 and 3 have the planes they had')
hull = light('hull'); up = hull > base
say((hull >= base).all() and up.any(), f'hull: nowhere darker than today, lighter at {100 * up.any(0).mean():.1f} % of the places')
p = light('placebo-hull'); say((p >= base).all(), f'hull, table 24 planes off: lighter at {100 * (p > base).any(0).mean():.1f} %, by a mean of {np.mean(p - base):.3f} DN against {np.mean(hull - base):.3f}')
say(not same('placebo-card', 'near-card'), 'near, table 24 planes off: another picture (the table is read)')
taken = json.loads((name('lua') / 'fold.json').read_text())['taken']; all_ = doc['taken']
say(taken == [n for n in all_ if 30 <= n <= 100 or n % 3 == 0], f'script: just the {len(taken)} planes of {len(all_)} that it asks for')
