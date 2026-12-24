"""Second round, lines only: is it the judge or the size at which the judge looks?   make <master> <scan> <out> | grade <out> <answers>

Made after the first round found none of 20 lines, where chance had made 10 of the 12 paired lines blue. Here the three colours are balanced and each dot has a stated height ON THE SCREEN:
its channel is raised by 60 or 120 codes of 255 over the median of its place, whatever the place. 24 crops of 160 px at native size, 24 other crops of 160 px at four times
(nearest). In each half 18 are salted (3 colours x 2 heights x 3) and 6 are not. Answer 0 or the quarter."""
import json
import pathlib
import secrets
import sys

import cv2
import numpy as np

S, argv = 160, sys.argv


def develop(v):
    v = np.maximum(v, 0) * 8
    v = v / (1 + v) * 1.25
    return (np.clip(np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), 0, 1) * 255 + .5).astype(np.uint8)


if argv[1] == 'make':
    import tifffile
    f, scan, out = argv[2], pathlib.Path(argv[3]), pathlib.Path(argv[4])
    p = tifffile.TiffFile(f).pages[0]
    M = np.memmap(f, p.dtype.newbyteorder(p.parent.byteorder), 'r', p.dataoffsets[0], p.shape)
    ref = np.load(scan / 'refc.npy', mmap_mode='r')[1][::16, ::16].astype(np.float32) * 15872
    rng = np.random.default_rng(secrets.randbits(64))
    ok = np.argwhere((ref > 25) & (ref < 1200))
    ok = ok[(ok[:, 0] > 6) & (ok[:, 0] < 190) & (ok[:, 1] > 6) & (ok[:, 1] < 290)]
    key = {}
    for name, z, cols in (('native', 1, 8), ('large', 4, 2)):
        T = [(c, h) for c in range(3) for h in (60, 120) for _ in range(3)] + [(None, 0)] * 6
        T = [T[i] for i in rng.permutation(24)]
        per = 24 if z == 1 else 4
        for s in range(0, 24, per):
            w = S * z
            sheet = np.full((per // cols * (w + 26), cols * (w + 14), 3), 60, np.uint8)
            for j, (c, h) in enumerate(T[s:s + per]):
                y, x = ok[rng.integers(len(ok))] * 32 - S // 2
                im = develop(np.asarray(M[y:y + S, x:x + S]).astype(np.float32)).astype(int)
                at = rng.uniform(36, S - 36, 2)
                if c is not None:
                    n, t, L = rng.integers(8, 13), rng.uniform(0, np.pi), rng.uniform(50, 70)
                    here = np.median(im[int(at[1]) - 20:int(at[1]) + 20, int(at[0]) - 20:int(at[0]) + 20, c])
                    for i in range(n):
                        q = (i / (n - 1) - .5) * L
                        u, v = int(round(at[0] + q * np.cos(t))), int(round(at[1] + q * np.sin(t)))
                        im[v:v + 2, u:u + 2, c] = np.maximum(im[v:v + 2, u:u + 2, c], here + h)
                im = np.clip(im, 0, 255).astype(np.uint8).repeat(z, 0).repeat(z, 1)
                yy, xx = j // cols * (w + 26), j % cols * (w + 14)
                sheet[yy + 24:yy + 24 + w, xx:xx + w] = im
                k = '%s %d' % (name, s + j + 1)
                cv2.putText(sheet, k, (xx + 4, yy + 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA)
                key[k] = dict(colour='none' if c is None else 'RGB'[c], height=h, answer='0' if c is None else str(1 + int(at[0] > S / 2) + 2 * int(at[1] > S / 2)), origin=[int(x), int(y)], at=at.round(1).tolist())
            cv2.imwrite(str(out / ('%s-%d.png' % (name, s // per + 1))), sheet[..., ::-1])
    json.dump(key, open(out / 'KEY-do-not-open.json', 'w'))
elif argv[1] == 'grade':
    key = json.load(open(pathlib.Path(argv[2]) / 'KEY-do-not-open.json'))
    A = {' '.join(q.split()[:2]): q.split()[2] for q in open(argv[3]).read().splitlines() if q.strip()}
    assert set(A) == set(key)
    for n in ('native', 'large'):
        K = {k: v for k, v in key.items() if k.startswith(n)}
        print(n, '| fault named where none was: %d of %d' % (sum(A[k] != '0' for k, v in K.items() if v['answer'] == '0'), sum(v['answer'] == '0' for v in K.values())))
        for h in (60, 120):
            print('   height %3d |' % h, ' | '.join('%s found %d of 3' % (c, sum(A[k] == v['answer'] for k, v in K.items() if v['colour'] == c and v['height'] == h)) for c in 'RGB'),
                  '| wrong quarter %d' % sum(A[k] not in ('0', v['answer']) for k, v in K.items() if v['height'] == h))
