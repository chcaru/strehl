"""qf-fringes stage 2: red and blue against green in the RAW frames of one focal plane, with nothing of the engine but the
group offsets it wrote down. python -I raws.py <out dir> <name> <result.four-shot-groups.json> <plane,plane,...>
Per plane, in the sensor's own pixels, white balance left out (the measure does not depend on it):
  group    four shots placed at their whole-photosite offsets: every site has a measured red, green and blue
  own      member 1 alone, each colour interpolated from its own sites only
  malvar   member 1 alone through the engine's kind of demosaic (Malvar 2004), which borrows green's detail
Writes <name>-<plane>-<kind>.npy (fr.tiles, no lateral-colour correction anywhere)."""
import json, pathlib, subprocess, sys, tempfile; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cv2, numpy as np, rawpy, fr
TOOL = 'C:/strehl-scratch/impl/qf-fringes/bin/strehl-raw-archive.exe'
W, H = fr.W, fr.H


def raw(p):
    p = pathlib.Path(p)
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/qf-fringes/tmp') as t:
        if p.suffix == '.straw':
            subprocess.run([TOOL, 'restore', str(p), '--output-dir', t], check=True, capture_output=True); q = pathlib.Path(t) / p.name[:-6]
        else: q = p
        with rawpy.imread(str(q)) as r:
            a = r.raw_image.copy(); s = r.sizes; b = r.black_level_per_channel[0]
            x0, y0 = (s.crop_left_margin, s.crop_top_margin) if s.crop_width == W else (32, 20)
    return a[y0 - 8:y0 + H + 8, x0 - 8:x0 + W + 8].astype(np.float32) - b      # 8 px of margin all round


def follow(m1):
    """The three RAWs after member 1, by name."""
    p = pathlib.Path(m1); k = int(p.name[6:12]); return [p.with_name('frame-%06d%s' % (k + i, p.name[12:])) for i in range(4)]


def colour(x, y): return (np.asarray(y) % 2) + (np.asarray(x) % 2)       # RGGB: 0 red, 1 green, 2 blue


def assemble(m, off):
    s = np.zeros((H, W, 3), np.float32); n = np.zeros((H, W, 3), np.uint8); yy, xx = np.mgrid[0:H, 0:W]
    for a, (ox, oy) in zip(m, off):
        c = colour(xx + ox, yy + oy); v = a[8 + oy:8 + oy + H, 8 + ox:8 + ox + W]
        for k in range(3): q = c == k; s[..., k][q] += v[q]; n[..., k][q] += 1
    assert n.min() >= 1, 'offsets do not cover the four parities'
    return s / n


def own(a, ox=0., oy=0.):
    """Each colour from its own sites only ([1 2 1] weights), as strehl_core::ca_refine::measure_mosaic."""
    a = a[8:8 + H, 8:8 + W]; yy, xx = np.mgrid[0:H, 0:W]; c = colour(xx, yy); k = np.float32([[1, 2, 1], [2, 4, 2], [1, 2, 1]]); o = np.empty((H, W, 3), np.float32)
    for q in range(3): m = (c == q).astype(np.float32); o[..., q] = cv2.filter2D(a * m, -1, k) / cv2.filter2D(m, -1, k)
    return o


def malvar(a):
    """Malvar, He and Cutler 2004, the published 5 x 5 filters, on RGGB."""
    a = a[6:10 + H, 6:10 + W]; yy, xx = np.mgrid[0:H, 0:W]; F = lambda k: cv2.filter2D(a, -1, np.float32(k) / 8)[2:-2, 2:-2]
    g = F([[0, 0, -1, 0, 0], [0, 0, 2, 0, 0], [-1, 2, 4, 2, -1], [0, 0, 2, 0, 0], [0, 0, -1, 0, 0]])
    h = [[0, 0, .5, 0, 0], [0, -1, 0, -1, 0], [-1, 4, 5, 4, -1], [0, -1, 0, -1, 0], [0, 0, .5, 0, 0]]; row, col = F(h), F(np.transpose(h))
    d = F([[0, 0, -1.5, 0, 0], [0, 2, 0, 2, 0], [-1.5, 0, 6, 0, -1.5], [0, 2, 0, 2, 0], [0, 0, -1.5, 0, 0]]); a = a[2:-2, 2:-2]; c = colour(xx, yy); e = yy % 2 == 0
    return np.dstack([np.where(c == 0, a, np.where(c == 2, d, np.where(e, row, col))), np.where(c == 1, a, g), np.where(c == 2, a, np.where(c == 0, d, np.where(e, col, row)))])


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); name = sys.argv[2]; G = {g['plane']: g for g in json.load(open(sys.argv[3]))['groups']}
    for p in map(int, sys.argv[4].split(',')):
        g = G[p]; m = [raw(f) for f in follow(g['member1'])]; off = [(0, 0)] + [tuple(q['offset']) for q in g['members']]
        print('%s plane %d target %s %s residuals %s gains %s' % (name, p, g.get('target'), g['verdict'], [np.round(q['residual'], 2).tolist() for q in g['members']], [round(q['gain'], 3) for q in g['members']]), flush=True)
        K = {}
        try: K['group'] = assemble([a / q for a, q in zip(m, [1] + [q['gain'] for q in g['members']])], off)
        except AssertionError as e: print('   ', e)
        if len(sys.argv) > 5: K['own'] = own(m[0]); K['malvar'] = malvar(m[0])
        dark = None
        for k, v in K.items():
            t = fr.tiles(v); np.save(out / ('%s-%d-%s.npy' % (name, p, k)), t); print(*fr.summary(t, '  %d %s' % (p, k), 60), sep='\n', flush=True)
