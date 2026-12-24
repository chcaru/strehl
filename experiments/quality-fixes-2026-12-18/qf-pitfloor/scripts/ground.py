"""The ground under the haze rule, on whole renders of the engine.    python -B ground.py master     (light)
    and: python -B ground.py pictures <develop program> <recipe> [<recipe> ...]      under render.py cmd; both after render.py be-off be-relative be-contrast

Ground = px joined to the picture's border, outside the closed outline of everything over 60 DN (Gauss 4 px, today's render), by distance from it. DN = the camera's green, got back from the
master by the inverse of the 3 x 3 that finished.py fitted. Then: what stands there in the engine's own finished picture (result.tiff, with its ground key), and in `strehl develop` with a recipe
and the ground key set as the desktop sets it. In the pictures: codes of 65535; 'black' = share of px at exactly 0 in all three colours; 8-bit 1 is 257."""
import json
import pathlib
import subprocess
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

G = pathlib.Path('G:/strehl-work/qf-pitfloor')
M = np.linalg.inv(np.array([[18.31, -2.18, -3.32], [-2.25, 11.54, -8.62], [-.18, -2.91, 25.23]]) * 1e-5)
CELLS = {'off': 'be-off', 'relative': 'be-relative', 'relative-contrast': 'be-contrast'}
ZONES = ((30, 60), (60, 150), (150, 400), (400, 9999))


def dn(cell):
    f = G / 'masters' / cell / 'master.tiff'
    m = tifffile.memmap(f, mode='r')
    (h, w, c), at = m.shape, m.offset
    del m
    return np.concatenate([np.fromfile(f, '<f4', 512 * w * c if y + 512 <= h else (h - y) * w * c, offset=at + 4 * y * w * c).reshape(-1, w, c) @ M[1].astype(np.float32) for y in range(0, h, 512)])


def say(name, v, zones, f):
    print('  %-20s %s' % (name, ' | '.join(f(v[z]) for z in zones)), flush=True)


def shown(name, t):
    say(name, t.max(2), Z, lambda q: 'black %.4f, 99.9 %% %5.0f, most %5.0f' % ((q == 0).mean(), np.percentile(q, 99.9), q.max()))


if __name__ != '__main__':
    pass
elif sys.argv[1] == 'master':
    import choice
    choice.light_only()
    d = {n: dn(c) for n, c in CELLS.items()}
    s = ndi.gaussian_filter(d['off'], 4)
    hot = s > 60
    n = 12
    small = hot[:hot.shape[0] // n * n, :hot.shape[1] // n * n].reshape(hot.shape[0] // n, n, -1, n).max((1, 3))
    body = ndi.binary_fill_holes(ndi.binary_closing(np.pad(small, 12), iterations=10)[12:-12, 12:-12])
    lab, _ = ndi.label(~body)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    body = ~np.isin(lab, edge[edge > 0])
    far = np.pad(np.kron(ndi.distance_transform_edt(~body) * n, np.ones((n, n))).astype(np.uint16), [(0, a - b * n) for a, b in zip(hot.shape, small.shape)], 'edge')
    shape = hot.shape
    del hot
    Z = [(far > a) & (far <= b) for a, b in ZONES]
    np.savez(G / 'stage/ground-mask.npz', far=far)
    del s
    print('px from the outline: ' + ' | '.join('%d to %d: %d px' % (*z, q.sum()) for z, q in zip(ZONES, Z)))
    print('master, DN of the green: mean / median / 99 % / 99.9 %')
    for k, v in d.items():
        say(k, v, Z, lambda q: '%6.2f %6.2f %6.1f %6.1f' % (q.mean(), np.median(q), np.percentile(q, 99), np.percentile(q, 99.9)))
    g = far > ZONES[0][0]
    del Z
    for k in list(d)[1:]:
        e = np.where(g, d[k] - d['off'], 0)
        b = e[:e.shape[0] // 64 * 64, :e.shape[1] // 64 * 64].reshape(e.shape[0] // 64, 64, -1, 64).mean((1, 3))
        w = g[:g.shape[0] // 64 * 64, :g.shape[1] // 64 * 64].reshape(g.shape[0] // 64, 64, -1, 64).mean((1, 3), dtype=np.float32) > .9
        q = np.where(w, b, 0)
        del e
        print('%s less off, by blocks of 64 px (%d): mean %.2f DN; over 5 DN: %d, over 20: %d, under -5: %d; share of the whole lift in the 5 %% of blocks with the most: %.2f' % (
            k, w.sum(), b[w].mean(), (q > 5).sum(), (q > 20).sum(), (q < -5).sum(), np.sort(b[w])[-max(w.sum() // 20, 1):].sum() / max(b[w].clip(0).sum(), 1e-9)))
        for i in np.argsort(-q, axis=None)[:12]:
            y, x = np.unravel_index(i, q.shape)
            print('     upright %d,%d: %+.1f DN on %.1f, %d px from the outline' % (y * 64 + 32, 9503 - x * 64 - 32, q[y, x], d['off'][y * 64:y * 64 + 64, x * 64:x * 64 + 64].mean(), far[y * 64 + 32, x * 64 + 32]))
else:
    far = np.load(G / 'stage/ground-mask.npz')['far']
    Z = [(far > a) & (far <= b) for a, b in ZONES]
    print('the engine\'s finished picture, its own ground key')
    for k, c in CELLS.items():
        t = tifffile.imread(G / 'masters' / c / 'result.tiff')
        shown(k, t if t.dtype == np.uint16 else (np.clip(t, 0, 1) * 65535).round())
    exe, tmp, up = sys.argv[2], G / 'work/ground.tiff', G / 'work/ground-up.tiff'
    tmp.parent.mkdir(exist_ok=True)
    for rec in sys.argv[3:]:
        print('developed by', pathlib.Path(rec).name)
        for k, c in CELLS.items():
            with tifffile.TiffFile(G / 'masters' / c / 'master.tiff') as f:          # turned upright, as the recipe's local tone expects
                p = f.pages[0]
                tifffile.imwrite(up, np.ascontiguousarray(np.rot90(f.asarray())), photometric='rgb', description=p.tags[270].value, metadata=None, software=p.tags[305].value, iccprofile=p.tags[34675].value, rowsperstrip=9)
            x = subprocess.run([exe, 'develop', str(up), '--recipe', rec, '--seed-ground-key', '--without-side-files', '--out', str(tmp)], capture_output=True, text=True)
            if x.returncode:
                sys.exit(x.stderr[-800:])
            t = np.rot90(tifffile.imread(tmp), -1)
            shown(k, t if t.dtype == np.uint16 else (np.clip(t, 0, 1) * 65535).round())
            tmp.unlink()
    up.unlink(missing_ok=True)
