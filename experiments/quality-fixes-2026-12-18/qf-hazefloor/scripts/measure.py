"""Default, rule and rule with the floor, side by side: the lines of expected-before-running.txt that finished masters can answer.

    python -B measure.py <tag> <default master> <rule master> <floor master> <scan folder> <whole npz of the rule> <whole npz of the floor> [dfly|st|jav|weevil]

The two npz are from the review's whole.py, run once with the rule's master and once with the floor's in the rule's place. Firm blocks as in its firm.py.
Green as the camera saw it is a sum of the master's colours, fitted on the default master (whole.py's A), DN.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile

tag, *fs, scan, n1, n2 = sys.argv[1:8]
extra = sys.argv[8:]
S = pathlib.Path(scan)
a, b = np.load(n1), np.load(n2)
assert np.array_equal(a['e0'], b['e0']) and np.array_equal(a['tex'], b['tex'])
H, W, N, PIN = 3168, 4752, 16, 15872.
G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q)  # noqa: E731
band = lambda v: G(v, .7) - G(v, 4)  # noqa: E731
blk = lambda v: v.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
green3 = lambda q: np.array(q if q.ndim == 2 else q[1], np.float32)  # noqa: E731
r, q = (green3(np.load(S / n, mmap_mode='r')) for n in ('refc.npy', 'refc6.npy'))
br = band(r)
sR = np.sqrt((blk(br).astype(np.float64) ** 2).mean(-1))
E = np.sqrt((blk(band(q) - br).astype(np.float64) ** 2).mean(-1)) / np.maximum(sR, 1e-9)
dl = np.abs(blk(q).mean(-1) / np.maximum(blk(r).mean(-1), 1e-6) - 1)
tex, mR = a['tex'], a['mR']
firm = tex & (E < .15) & (dl < .03)
faint = sR < .08 * mR
e = [a['e0'], a['e1'], b['e1']]
l = [np.abs(v) for v in (a['l0'], a['l1'], b['l1'])]
kept = lambda v: 100 * (v[0] - v[2]) / (v[0] - v[1]) if v[0] != v[1] else float('nan')  # noqa: E731
print('%s: textured %d, firm %d, of these faint (detail under 8 %% of the light) %d' % (tag, tex.sum(), firm.sum(), (firm & faint).sum()))
fails = firm & (e[0] > .5)
for n, k in (('firm, default fails', fails), ('  of these faint', fails & faint), ('  of these not faint', fails & ~faint), ('firm, all', firm), ('firm and faint, all', firm & faint)):
    if k.sum() < 5:
        print('   %-24s %d blocks' % (n, k.sum()))
        continue
    me, ml = [np.median(v[k]) for v in e], [100 * np.median(v[k]) for v in l]
    print('   %-24s %5d blocks | E default %.3f, rule %.3f, floor %.3f, kept %.0f %% | light off %.1f, %.1f, %.1f %%, kept %.0f %% | floor worse than the rule by 0.1 of E: %d (%.2f %%), better %d' % (
        n, k.sum(), *me, kept(me), *ml, kept(ml), (e[2][k] - e[1][k] > .1).sum(), 100 * (e[2][k] - e[1][k] > .1).mean(), (e[2][k] - e[1][k] < -.1).sum()))
bad = [firm & (v > .5) for v in e]
print('   firm blocks that fail: default %d, rule %d, floor %d; new with the rule %d, new with the floor %d, failing with the floor alone %d' % (
    *(v.sum() for v in bad), (bad[1] & ~bad[0]).sum(), (bad[2] & ~bad[0]).sum(), (bad[2] & ~bad[1] & ~bad[0]).sum()))
for n, k in (('floor worst against the rule', np.where(firm, e[2] - e[1], 0)), ('floor best against the rule', np.where(firm, e[1] - e[2], 0))):
    o = []
    for _ in range(6):
        j = np.unravel_index(k.argmax(), k.shape)
        o.append('%d,%d (%.2f, %.2f, %.2f)' % (j[1] * 32 + 16, j[0] * 32 + 16, *(v[j] for v in e)))
        k[max(j[0] - 6, 0):j[0] + 7, max(j[1] - 6, 0):j[1] + 7] = -9
    print('   %s (E default, rule, floor): %s' % (n, '; '.join(o)))
A = a['A']
M = [tifffile.memmap(f, mode='r') for f in fs]


def half(m, x, y, w, h):
    """green, DN, half size; x, y, w, h in half-size px"""
    return np.asarray(m[2 * y:2 * (y + h), 2 * x:2 * (x + w), :3]).astype(np.float32).reshape(h, 2, w, 2, 3).mean((1, 3)) @ A * PIN


def false_blocks(npz, x, y, w, h):
    """stsum.py's false light on masters: the light of a block over 1.5 times the greatest of the near planes and by over 10 DN."""
    out = []
    for f in npz:
        z = np.load(f)
        X, Y = int(z['bx'].min()) // 2, int(z['by'].min()) // 2
        bh, bw = z['tex'].shape
        if (X, Y) != (x, y):
            continue
        g = [half(m, x, y, bw * 16, bh * 16).reshape(bh, 16, bw, 16).mean((1, 3)) for m in M]
        hi = z['near'][1]
        fl = [z['inner'] & (v > 1.5 * hi) & (v - hi > 10) for v in g]
        out.append([v.sum() for v in fl] + [(fl[1] & ~fl[0]).sum(), (fl[2] & ~fl[0]).sum(), (fl[2] & ~fl[1] & ~fl[0]).sum()] + [v[f].max() if f.any() else 0 for v, f in zip(g, fl)])
        print('   false blocks at %d,%d (%d blocks inside): default %d, rule %d, floor %d | new: rule %d, floor %d, with the floor alone %d | brightest false block %.0f, %.0f, %.0f DN' % (2 * x, 2 * y, z['inner'].sum(), *out[-1]))


yy, xx = np.mgrid[-23:24, -23:24]
if 'dfly' in extra:
    ref = green3(np.load(S / 'refc6.npy', mmap_mode='r')) * PIN
    ring = (np.hypot(yy, xx) >= 10) & (np.hypot(yy, xx) <= 22.5)
    for x, y in ((6772, 1247), (7819, 1412), (2451, 2035)):
        x, y = x // 2, y // 2
        c = ref[y - 23:y + 24, x - 23:x + 24][ring].mean()
        print('   disc %d,%d: its plane\'s ring %.0f DN; over it default %.2f, rule %.2f, floor %.2f' % (2 * x, 2 * y, c, *(half(m, x - 23, y - 23, 47, 47)[ring].mean() / c for m in M)))


def spots(pl, w=5):
    """light in a square of 2 w half-size px, beside all planes' range there"""
    lo, hi = (np.load(S / n, mmap_mode='r') for n in ('low.npy', 'top.npy'))
    for x, y in pl:
        s = np.s_[y // 2 - w:y // 2 + w, x // 2 - w:x // 2 + w]
        v = [half(m, x // 2 - w, y // 2 - w, 2 * w, 2 * w).mean() for m in M]
        print('   place %d,%d: default %.0f, rule %.0f, floor %.0f DN; sharp plane %.0f, all planes %.0f to %.0f; the floor keeps %.0f %% of what the rule adds' % (
            x, y, *v, r[s].mean() * PIN, lo[s].mean() * PIN, hi[s].mean() * PIN, 100 * (v[2] - v[0]) / (v[1] - v[0]) if abs(v[1] - v[0]) > 1 else float('nan')))


if 'st' in extra:
    D = 'G:/strehl-work/qf-review-hazerule/out/guard-st%d.npz'
    false_blocks([D % 0], 1792, 640, 1792, 1408)
    z = np.load(D % 1)
    false_blocks([D % 1], int(z['bx'].min()) // 2, int(z['by'].min()) // 2, 0, 0)
    spots([(4431, 3248), (5775, 2576), (4239, 3088), (4655, 1776), (6559, 3552), (6350, 3750)])
if 'jav' in extra:
    spots([(2134, 1046), (2653, 669), (2652, 650), (2994, 554)], 8)
if 'weevil' in extra:
    spots([(5050, 3342), (5300, 2980)], 24)
