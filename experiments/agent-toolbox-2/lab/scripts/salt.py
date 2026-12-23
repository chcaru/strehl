"""How well does the agent that judges crops see a fault? Hidden faults of known size, planted in real crops.

    python -B salt.py make <master.tiff> <scan folder> <out folder>      sheets, and a key that the judge must not open
    python -B salt.py grade <out folder> <answers.txt>                   opens the key

Crops of 320 picture px, native, one fixed develop (green lifted three stops, a soft shoulder, sRGB). Three kinds of salt, all of a size that the records of this month name:
  disc   a smooth disc of light, radius 20 to 36 px, tinted like the crop, `level` times the light of its place added    (false patch, out-of-focus glint)
  loss   fine detail taken away in an ellipse of 24 to 44 px: `level` of it gone, the light kept                          (haze)
  line   a dashed line of 8 to 12 dots, 2 px each, 50 to 70 px long, one colour, `level` times the light of its place      (hot site)
PAIR sheets: the same crop twice, salted on one side, or on neither. The judge answers L, R or 0, and the kind. This is how the lanes judge a switch.
SOLO sheets: one crop, salted or not. The judge answers 0 or the quarter (1 top left, 2 top right, 3 bottom left, 4 bottom right). This is how a hunt looks.
The random numbers come from the system, not from a seed in the text. answers.txt: one line a trial, `<number> <answer> [kind]`."""
import json
import pathlib
import secrets
import sys

import cv2
import numpy as np

S = 320
LEV = {'disc': (.1, .25, .6, 1.5), 'loss': (.25, .5, .75, 1.), 'line': (.5, 1.5, 4., 10.)}


def show(v):
    v = np.maximum(v, 0) * 8
    v = v / (1 + v) * 1.25                     # soft shoulder
    v = np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
    return (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)


def salt(c, kind, lev, at, rng):
    c = c.copy()
    x, y = at
    gy, gx = np.mgrid[:S, :S]
    m = np.hypot(gx - x, gy - y) < 40
    here = np.median(c[m], 0)
    if kind == 'disc':
        r = rng.uniform(20, 36)
        a = 1 / (1 + np.exp((np.hypot(gx - x, gy - y) - r) / 1.5))
        c += a[..., None] * np.maximum(here, 1e-5) * lev
    elif kind == 'loss':
        a, b, t = rng.uniform(24, 44), rng.uniform(24, 44), rng.uniform(0, np.pi)
        u, v = (gx - x) * np.cos(t) + (gy - y) * np.sin(t), (gy - y) * np.cos(t) - (gx - x) * np.sin(t)
        w = 1 / (1 + np.exp((np.hypot(u / a, v / b) - 1) * 12))
        c = c + (w * lev)[..., None] * (cv2.GaussianBlur(c, (0, 0), 4) - c)
    else:
        n, t, L, k = rng.integers(8, 13), rng.uniform(0, np.pi), rng.uniform(50, 70), rng.integers(0, 3)
        for i in range(n):
            q = (i / (n - 1) - .5) * L
            u, v = int(round(x + q * np.cos(t))), int(round(y + q * np.sin(t)))
            if 0 <= u < S - 2 and 0 <= v < S - 2:
                c[v:v + 2, u:u + 2, k] += np.maximum(here.max(), 1e-4) * lev
    return c


if sys.argv[1] == 'make':
    import tifffile
    f, scan, out = sys.argv[2], pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
    p = tifffile.TiffFile(f).pages[0]
    M = np.memmap(f, p.dtype.newbyteorder(p.parent.byteorder), 'r', p.dataoffsets[0], p.shape)
    ref = np.load(scan / 'refc.npy', mmap_mode='r')[1][::16, ::16].astype(np.float32) * 15872      # every 32nd picture px
    rng = np.random.default_rng(secrets.randbits(64))
    ok = np.argwhere((ref > 25) & (ref < 1200))
    ok = ok[(ok[:, 0] > 6) & (ok[:, 0] < 190) & (ok[:, 1] > 6) & (ok[:, 1] < 290)]

    def crop():
        y, x = ok[rng.integers(len(ok))] * 32 - S // 2
        return np.asarray(M[y:y + S, x:x + S]).astype(np.float32), (int(x), int(y))

    def spot():
        return rng.uniform(50, S - 50, 2)
    pairs = [(k, i) for k in LEV for i in range(4) for _ in range(3)] + [('none', 0)] * 12
    solos = [(k, i) for k in LEV for i in range(4) for _ in range(2)] + [('none', 0)] * 12
    key = {}
    for name, T in (('pair', pairs), ('solo', solos)):
        T = [T[i] for i in rng.permutation(len(T))]
        w, cols, rows = (2 * S + 6, 2, 3) if name == 'pair' else (S, 4, 3)
        for s in range(0, len(T), cols * rows):
            sheet = np.full((rows * (S + 26), cols * (w + 14), 3), 60, np.uint8)
            for j, (k, i) in enumerate(T[s:s + cols * rows]):
                c, o = crop()
                at = spot()
                t = c if k == 'none' else salt(c, k, LEV[k][i], at, rng)
                side = int(rng.integers(2))
                im = show(t) if name == 'solo' else np.concatenate([show(c if side else t), np.full((S, 6, 3), 60, np.uint8), show(t if side else c)], 1)
                yy, xx = j // cols * (S + 26), j % cols * (w + 14)
                sheet[yy + 24:yy + 24 + S, xx:xx + w] = im
                cv2.putText(sheet, '%s %d' % (name, s + j + 1), (xx + 4, yy + 18), cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 1, cv2.LINE_AA)
                key['%s %d' % (name, s + j + 1)] = dict(kind=k, level=LEV[k][i] if k != 'none' else 0, answer='0' if k == 'none' else ('LR'[side] if name == 'pair' else str(1 + int(at[0] > S / 2) + 2 * int(at[1] > S / 2))), origin=o, at=[round(float(v)) for v in at])
            cv2.imwrite(str(out / ('%s-%d.png' % (name, s // (cols * rows) + 1))), sheet[..., ::-1])
    json.dump(key, open(out / 'KEY-do-not-open.json', 'w'))
    print('sheets written')
else:
    out = pathlib.Path(sys.argv[2])
    key = json.load(open(out / 'KEY-do-not-open.json'))
    A = {' '.join(q.split()[:2]): q.split()[2:] for q in open(sys.argv[3]).read().splitlines() if q.strip()}
    for name in ('pair', 'solo'):
        K = {k: v for k, v in key.items() if k.startswith(name)}
        assert all(k in A for k in K), [k for k in K if k not in A]
        z = [k for k, v in K.items() if v['kind'] == 'none']
        print('%s: %d with no fault, a fault named in %d' % (name, len(z), sum(A[k][0] != '0' for k in z)))
        for kind in LEV:
            print('   %-5s' % kind, ' | '.join('level %-5g found %d of %d' % (l, sum(A[k][0] == v['answer'] for k, v in K.items() if v['kind'] == kind and v['level'] == l), sum(v['kind'] == kind and v['level'] == l for v in K.values())) for l in LEV[kind]),
                  '| wrong place named', sum(A[k][0] not in ('0', v['answer']) for k, v in K.items() if v['kind'] == kind))
