"""Why the ground key is or is not seeded on a master, and a key measured by hand on the ground when it is not.

    python groundfit.py <master.tiff> [<recipe in> <recipe out> [<register json>]]

A port of `ground-key.rs` (robust rule): 32 px blocks, ground where a block's median is at most 2 times the floor and its 95th
percentile at most 1.5 times its median, floor = the first of the frame's 5th, 10th ... 25th percentiles that gives a region of 4 %.
Prints the largest region at each floor, and which of the two tests loses the blocks. The hand key uses the region
the rule found on pass 1 (saved when that master is read), and the engine's own steps after that: the region's median, and one stop
over the 99.9th percentile of the key in blocks whose neighbours are all ground. Control: on a master the engine did seed, the port must give the engine's numbers, and the hand key come close.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

import keyholes as K

y = np.asarray(tifffile.memmap(sys.argv[1])) @ K.LUM
h, w = y.shape
q = y[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2).mean((1, 3))
bh, bw = q.shape[0] // 16, q.shape[1] // 16
b = q[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16).transpose(0, 2, 1, 3).reshape(bh, bw, 256)
m, p95 = np.median(b, 2), np.percentile(b, 95, axis=2)


def comp(c):
    n, lab, st, _ = cv2.connectedComponentsWithStats(c.astype(np.uint8), connectivity=4)
    return lab, st[:, 4]


def threshold(region, ped):
    inner = cv2.erode(region.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=1) > 0
    k = K.key(y, ped)
    px = np.zeros((h, w), bool)
    px[:bh * 32, :bw * 32] = np.kron(inner, np.ones((32, 32), bool))
    return 2 * float(np.percentile(k[px], 99.9)), px, k


done = False
for pct in (5, 10, 15, 20, 25):
    f = np.percentile(m, pct)
    if f <= 0:
        print('floor at %d %%: under zero' % pct)
        continue
    dark, flat = (m > 0) & (m <= 2 * f), p95 <= 1.5 * m
    s = [comp(c)[1][1:].max(initial=0) / m.size for c in (dark & flat, dark, flat)]
    print('floor at %d %% = %.6f: largest region dark and flat %.2f %%, dark alone %.2f %%, flat alone %.2f %%' % (pct, f, *(100 * v for v in s)))
    if not done and s[0] >= .04:
        lab, sz = comp(dark & flat)
        reg = np.isin(lab, [i for i in range(1, len(sz)) if sz[i] >= .002 * m.size])
        ped = float(np.median(b[reg]))
        t, _, _ = threshold(reg, ped)
        print('  PORT seeds: share %.1f %%, pedestal %.6f, threshold %.6f' % (100 * reg.mean(), ped, t))
        done = True
REG = 'C:/strehl-scratch/impl/qf-javanicafinish/work/ground-region-p1.npy'
if done:
    np.save(REG, reg)
reg = np.load(REG)
if len(sys.argv) > 4:       # the same region moved to this master's frame by register.py's map; blocks wholly inside it
    a = np.zeros((h, w), np.uint8)
    a[:bh * 32, :bw * 32] = np.kron(reg, np.ones((32, 32), np.uint8))
    a = cv2.warpAffine(a, np.array(json.load(open(sys.argv[4]))['affine']), (w, h), flags=cv2.INTER_NEAREST)
    reg = a[:bh * 32, :bw * 32].reshape(bh, 32, bw, 32).min((1, 3)) > 0
# region          # the blocks the engine's rule found on pass 1, used on every master of the same animal and frame
ped = float(np.median(b[reg]))
t, px, k = threshold(reg, ped)
print('same region as on pass 1: pedestal %.6f, threshold %.6f; block median 10/50/90 %% %.6f %.6f %.6f; p95 over median, median %.2f, share flat (1.5) %.1f %%' % (
    ped, t, *np.percentile(m[reg], (10, 50, 90)), np.median((p95 / m)[reg]), 100 * (p95[reg] <= 1.5 * m[reg]).mean()))
print('  region not black with it: %.4f %%; frame at or under it: %.1f %%' % (100 * (k[px] > t).mean(), 100 * (k <= t).mean()))
for n, x0, y0 in (('right', 8900, 2000), ('low', 8000, 5900)):
    c = y[y0:y0 + 256, x0:x0 + 256]
    d = c - cv2.GaussianBlur(c, (0, 0), 2)
    print('  ground %s: median %.6f, fine noise %.7f' % (n, np.median(c), 1.4826 * np.median(np.abs(d))))
if len(sys.argv) > 2:
    r = json.load(open(sys.argv[2]))
    r['ground_key_seeded'] = True
    r['backdrop'] = dict(threshold=round(t, 8), softness=1.0, key='ground', pedestal=round(ped, 8))
    json.dump(r, open(sys.argv[3], 'w', newline='\n'), indent=1)
