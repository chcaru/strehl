"""Review qf-restack: the dragonfly's brightest glint in the RAWs of one plane (base group and its own
companion), per 2 x 2 quad.

    python -I glintraw.py <dump dir> <base member 1 number> <companion member 1 number> [ratio]

Reads the qfr-rawdump region files (<stem>.u16) and facts.jsonl in <dump dir>. Per quad of member 1 of each
group: R, the two greens' mean, B above black. Reports, over the region:
  - base quads with each pattern of pinned channels (R, G, B: which are at the container pin);
  - in those quads, the companion's values times the measured ratio (the median of base / companion over quads
    whose three colours are all between 0.2 and 0.7 of the base's white, or the ratio given, the engine's
    measured one for the pair from the render's highlight report), so the true colour where the base clips;
  - the same quads' colour after white balance and the decoder's camera matrix, in linear Rec.709 and Rec.2020,
    as hue and chroma figures, and the share whose Rec.709 red is negative (outside Rec.709);
  - the consistency check: where the base's R is unpinned but G and B are pinned, base R against companion R x
    ratio (they must agree within noise if the ratio and the placement are right; the frames are member 1 of
    groups taken seconds apart, so no alignment is applied: the check reads small shifts as scatter).
"""
import json
import pathlib
import sys

import numpy as np

PIN = 16381
XYZ_TO_709 = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
XYZ_TO_2020 = np.array([[1.7167, -0.3557, -0.2534], [-0.6667, 1.6165, 0.0158], [0.0176, -0.0428, 0.9421]])


def load(d, n, facts):
    stem = 'frame-%06d' % n
    f = next(x for x in facts if x['frame'].startswith(stem))
    x0, y0, w, h = f['region']
    a = np.fromfile(d / (stem + '.u16'), '<u2').reshape(h, w).astype(np.float64)
    return a, f


def quads(a, black):
    r = a[0::2, 0::2]
    g = 0.5 * (a[0::2, 1::2] + a[1::2, 0::2])
    b = a[1::2, 1::2]
    pin = np.stack([a[0::2, 0::2] >= PIN, (a[0::2, 1::2] >= PIN) | (a[1::2, 0::2] >= PIN), a[1::2, 1::2] >= PIN], -1)
    return np.stack([r, g, b], -1) - black, pin


def main():
    d = pathlib.Path(sys.argv[1])
    facts = [json.loads(line) for line in open(d / 'facts.jsonl', encoding='utf-8')]
    nb, nc = int(sys.argv[2]), int(sys.argv[3])
    ab, fb = load(d, nb, facts)
    ac, fc = load(d, nc, facts)
    black, white = fb['black'], fb['white']
    qb, pb = quads(ab, black)
    qc, pc = quads(ac, black)
    full = white - black
    print('base %s, companion %s, region %s, black %.0f white %.0f' % (fb['frame'], fc['frame'], fb['region'],
                                                                       black, white))
    print('companion pinned quads (any channel): %d of %d' % (int(pc.any(-1).sum()), pc[..., 0].size))
    ok = (qb > 0.2 * full).all(-1) & (qb < 0.7 * full).all(-1) & (qc > 50).all(-1)
    ratio = float(np.median(qb[ok] / qc[ok])) if ok.sum() > 50 else float('nan')
    print('ratio base / companion over %d unpinned quads: %.2f' % (int(ok.sum()), ratio))
    if len(sys.argv) > 4:
        ratio = float(sys.argv[4])
        print('ratio used: %.3f (given)' % ratio)
    g_ok = (qb[..., 1] > 0.2 * full) & (qb[..., 1] < 0.7 * full) & (qc[..., 1] > 30)
    print('check: base G / companion G over %d quads with G between 0.2 and 0.7 of white: median %.2f' % (
        int(g_ok.sum()), float(np.median(qb[..., 1][g_ok] / qc[..., 1][g_ok])) if g_ok.any() else float('nan')))
    names = ['R', 'G', 'B']
    for pat in sorted({tuple(p) for p in pb.reshape(-1, 3)}):
        m = (pb == np.array(pat)).all(-1)
        if not any(pat):
            continue
        print('base quads pinned in %-5s: %6d' % (''.join(n for n, p in zip(names, pat) if p), int(m.sum())))
    wb = np.array(fb['wb_gains'])
    cam = np.array(fb['xyz_to_cam_rgb'])
    cam_to_xyz = np.linalg.inv(cam)
    # Normalise so that the white-balanced camera white (1, 1, 1) maps to D65 XYZ's luminance 1.
    for label, sel in (('G and B pinned, R not', (pb == [False, True, True]).all(-1)),
                       ('all three pinned', pb.all(-1)),
                       ('any pinned', pb.any(-1))):
        n = int(sel.sum())
        if n == 0:
            continue
        t = qc[sel] * ratio
        bal = t * wb
        xyz = bal @ cam_to_xyz.T
        x709 = xyz @ XYZ_TO_709.T
        x2020 = xyz @ XYZ_TO_2020.T
        y = xyz[:, 1]
        print('%s: %d quads; companion x ratio, camera RGB above black, median R %.0f G %.0f B %.0f '
              '(G / R %.2f, B / R %.2f); after white balance R:G:B median %.2f : 1 : %.2f' % (
                  label, n, *np.median(t, 0), np.median(t[:, 1] / np.maximum(t[:, 0], 1)),
                  np.median(t[:, 2] / np.maximum(t[:, 0], 1)), np.median(bal[:, 0] / bal[:, 1]),
                  np.median(bal[:, 2] / bal[:, 1])))
        print('   linear Rec.709 R:G:B over Y, median %.2f : %.2f : %.2f; Rec.709 red negative in %.0f %% of them; '
              'Rec.2020 red negative in %.0f %%' % (np.median(x709[:, 0] / y), np.median(x709[:, 1] / y),
                                                     np.median(x709[:, 2] / y), 100 * np.mean(x709[:, 0] < 0),
                                                     100 * np.mean(x2020[:, 0] < 0)))
        if label.startswith('G and B'):
            rb = qb[sel][:, 0]
            rc = qc[sel][:, 0] * ratio
            print('   consistency: base R / (companion R x ratio) median %.3f, quartiles %.3f %.3f' % (
                np.median(rb / np.maximum(rc, 1)), *np.percentile(rb / np.maximum(rc, 1), [25, 75])))


if __name__ == '__main__':
    main()
