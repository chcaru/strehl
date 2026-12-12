"""Lane restore-gear, round 4, item 5: switch 2 alone on stacks that pass the tile limit today, and switches 1 and 2
together on the 1 s and 3.2 s scarab stacks under windows-first. Every reading against today's render (the bound).

  python measure4.py single <out.json> <stack> <off> <today> <arm> [<arm> ...]
      one capture: R3's ring reading of each restored render against the unrestored one; the amplitude ratio per
      ring on textured, smooth, dark and ground tiles over today; the ground's level and banding.
  python measure4.py pair <out.json> <C pair> <arm pair> [<arm pair> ...]
      B5 and B6 as an arm pair (lane pair's instrument, round 5's tiles, measure5.py): detail, noise and detail over
      noise on textured tiles over round 5's unrestored arm, and against a blind unsharp mask of round 5's arm matched
      to the arm's ring-3 noise power on textured tiles: H = 1 + k (1 - exp(-2 pi^2 f^2)) (Gaussian sigma 1 px),
      applied in the Fourier domain to the same tiles, k found by bisection. "Detail over the matched mask" is the
      arm's detail amplitude over the mask's: 1 where the arm is no more than sharpening.
  Pairs are written b5tag+b6tag.
"""
import importlib.util
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


def load_module(name, file):
    s = importlib.util.spec_from_file_location(name, HERE / file)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def single(out, stack, off, today, arms):
    r3 = load_module('r3', 'r3_settle.py')
    m5 = load_module('m5', 'measure5.py')
    res = {'stack': stack, 'off': off, 'today': today, 'ring': {}, 'ground': None}
    u = r3.green(off)
    body = r3.body_level(u)
    for tag in [today] + arms:
        res['ring'][tag] = r3.ring_reading(u, r3.green(tag), body)
        print('%s: ring over %s: %s' % (tag, off, json.dumps(res['ring'][tag])))
    del u, body
    p = pathlib.Path(out)
    m5.same(str(p.with_name(p.stem + '-same.json')), today, arms)
    m5.ground(str(p.with_name(p.stem + '-ground.json')), off, [today] + arms)
    p.write_text(json.dumps(res, indent=1) + '\n')


def pair(out, cpair, arms):
    m5 = load_module('m5', 'measure5.py')
    M = m5.M
    sel = m5.select()
    cls = m5.classes(sel)
    c5, c6 = cpair.split('+')
    tags = [c5, c6] + [t for a in arms for t in a.split('+')]
    M.extract(tags)
    tex = cls['lit_texture']
    FR = M.FR
    Hg = np.exp(-2 * np.pi ** 2 * FR ** 2)
    F5, l5 = M.spectra(c5)
    F6, l6 = M.spectra(c6)
    NC, CC, _, _ = M.pair_terms(c5, c6)

    def usm(k):
        H = (1 + k * (1 - Hg)).astype(np.complex64)
        N, Cr, _, _ = M.pair_terms(c5, c6, F1=(F5 * H, l5), F2=(F6 * H, l6))
        return N, Cr

    def ring_ratio(Nx, Cx, r):
        n = np.median(M.chsum(Nx)[tex, r] / M.chsum(NC)[tex, r])
        d = np.median(np.sqrt(np.clip(M.chsum(Cx)[tex, r], 0, None) / np.clip(M.chsum(CC)[tex, r], 1e-30, None)))
        return float(n), float(d)

    res = {'C': cpair, 'arms': {}}
    for a in arms:
        x5, x6 = a.split('+')
        NX, CX, _, _ = M.pair_terms(x5, x6)
        target = ring_ratio(NX, CX, 2)[0]
        lo, hi = 0.0, 4.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if ring_ratio(*usm(mid), 2)[0] < target:
                lo = mid
            else:
                hi = mid
        k = 0.5 * (lo + hi)
        NU, CU = usm(k)
        rows = []
        for r in range(len(M.RINGS)):
            nx, dx = ring_ratio(NX, CX, r)
            nu, du = ring_ratio(NU, CU, r)
            rows.append(dict(noise=nx, detail=dx, usm_noise=nu, usm_detail=du, over_usm=dx / du))
        res['arms'][a] = dict(k=k, rings=rows)
        print('%s over %s, textured tiles: matched mask k %.3f' % (a, cpair, k))
        for r, row in enumerate(rows):
            print('  ring %d: detail %.3f noise %.3f | mask detail %.3f noise %.3f | detail over the mask %.3f' % (
                r + 1, row['detail'], row['noise'], row['usm_detail'], row['usm_noise'], row['over_usm']))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'single':
        single(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6:])
    else:
        pair(sys.argv[2], sys.argv[3], sys.argv[4:])
