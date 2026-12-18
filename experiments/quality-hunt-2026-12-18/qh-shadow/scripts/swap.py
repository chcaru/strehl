"""Lane qh-shadow, test 2: the fold's weight on one plane at its own depth, from the swap experiment.

    python swap.py <render dir> <out.json>

pf-off (the product's 64 base groups, restoration off) and pfs-off (the same with the group at 60 680 swapped for
repeat-set group 2), and the odd half ho-off / hos-off (32 planes, step 34, the same swap). Everything else being
identical, the masters differ by w x (g_product - g_repeat) at each place, w the fold's normalised weight on that
plane there (as the fold forms it from that group's evidence). The two groups' difference is read from their own
single-group renders (pp41-off, p1a-mean), registered onto each other. On 64 px tiles where cu-def's depth map puts
the surface within 1.5 planes of 60 680 (in focus there: w is at its peak), per band (luminance):
    w^2 = P(pf - pfs) / P(pp41 - p1a)
and, if the weights through focus are Gaussian in plane index (the documents' model, DERIVED), the fold's
effective number of planes averaged N_eff = sqrt(2) / w (1 when w = 1: one plane taken alone). Tiles are chosen by
depth and level only (independent of the readings). Control: tiles far from that depth (more than 6 planes away)
must read w near 0.
"""
import json
import os
import sys

import numpy as np
import tifffile

import reg
import shadow as S

R, out = sys.argv[1], sys.argv[2]
mp = lambda t: S.master(os.path.join(R, t, 'master.tiff'))  # noqa: E731
pf, pfs, ho, hos, g1, g2 = (mp(t) for t in ('pf-off', 'pfs-off', 'ho-off', 'hos-off', 'pp41-off', 'p1a-mean'))
fg = reg.fit(g1, g2)
fs = reg.fit(pf, pfs)
fh = reg.fit(ho, hos)
fpf_h = reg.fit(pf, ho)
print('registration: p1a onto pp41', round(fg['rms'], 3), fg['mean_shift'], '| pfs onto pf', round(fs['rms'], 3),
      fs['mean_shift'], '| hos onto ho', round(fh['rms'], 3), fh['mean_shift'], '| ho onto pf', round(fpf_h['rms'], 3),
      fpf_h['mean_shift'], flush=True)
with tifffile.TiffFile('C:/strehl-scratch/impl/qh-compute/render/cu-def/result.depth.tif') as tf:
    foc = tf.pages[0].asarray().astype(float)
    con = tf.pages[1].asarray().astype(float)
B = [(0.02, 0.06), (0.06, 0.15), (0.15, 0.30), (0.30, 0.43), (0.43, 0.50)]
rows = []
for y in range(128, 6336 - 192, 64):
    for x in range(128, 9504 - 192, 64):
        fz = foc[y // 16:(y + 64) // 16, x // 16:(x + 64) // 16]
        cz = con[y // 16:(y + 64) // 16, x // 16:(x + 64) // 16]
        if (cz > 0).mean() < 0.75:
            continue
        dz = float(np.median(fz)) - 40
        if not (abs(dz) <= 1.5 or abs(dz) >= 6):
            continue
        a = S.lum(S.crop(pf, y, x, 64))
        if a.mean() < 0.004:
            continue
        b = S.lum(reg.aligned_crop(pfs, fs, y, x, 64))
        # the odd half in pf's frame: the tile there, and its swap
        h1 = S.lum(reg.aligned_crop(ho, fpf_h, y, x, 64))
        # hos onto ho, then ho's frame onto pf's: compose the two shifts at this point
        sy1, sx1 = reg.shift_at(fpf_h, y + 32, x + 32)
        sy2, sx2 = reg.shift_at(fh, y + 32 - sy1, x + 32 - sx1)
        comp = dict(cy=[fpf_h['cy'][0] + sy2, 0, 0], cx=[fpf_h['cx'][0] + sx2, 0, 0])
        comp['cy'][0] = sy1 + sy2
        comp['cx'][0] = sx1 + sx2
        h2 = S.lum(reg.aligned_crop(hos, comp, y, x, 64))
        # the two groups' difference, read in the pp41 frame at the same scene place (pf -> pp41 offset is small:
        # both are the product's geometry for that frame up to the stack's coverage scale; registered)
        r = dict(y=y, x=x, dz=dz, lev=float(a.mean()))
        for lo, hi in B:
            k = '%.2f' % lo
            r['full' + k] = S.band_power(a - b, lo, hi)
            r['half' + k] = S.band_power(h1 - h2, lo, hi)
        rows.append(r)
# the groups' difference on the same tiles: pp41 is in the product's single-frame geometry; register pp41 onto pf
fgp = reg.fit(pf, g1)
for r in rows:
    y, x = r['y'], r['x']
    a = S.lum(reg.aligned_crop(g1, fgp, y, x, 64))
    sy1, sx1 = reg.shift_at(fgp, y + 32, x + 32)
    sy2, sx2 = reg.shift_at(fg, y + 32 - sy1, x + 32 - sx1)
    b = S.lum(reg.aligned_crop(g2, dict(cy=[sy1 + sy2, 0, 0], cx=[sx1 + sx2, 0, 0]), y, x, 64))
    for lo, hi in B:
        r['grp%.2f' % lo] = S.band_power(a - b, lo, hi)
res = dict(registration=dict(g=fg, s=fs, h=fh, pf_h=fpf_h, pf_g1=fgp), tiles_at=sum(abs(r['dz']) <= 1.5 for r in rows),
           tiles_far=sum(abs(r['dz']) >= 6 for r in rows))
for name, sel in (('at 60 680 (|dz| <= 1.5)', [r for r in rows if abs(r['dz']) <= 1.5]),
                  ('control: far (|dz| >= 6)', [r for r in rows if abs(r['dz']) >= 6]),
                  ('at, dark (lum < 0.03)', [r for r in rows if abs(r['dz']) <= 1.5 and r['lev'] < 0.03])):
    e = dict(n=len(sel))
    for lo, hi in B:
        k = '%.2f' % lo
        g = np.array([r['grp' + k] for r in sel])
        for arm in ('full', 'half'):
            v = np.array([r[arm + k] for r in sel])
            w2 = float(np.sum(v) / max(np.sum(g), 1e-30))
            e['w_%s_%s' % (arm, k)] = round(float(np.sqrt(max(w2, 0))), 3)
            e['Neff_%s_%s' % (arm, k)] = round(float(np.sqrt(2) / max(np.sqrt(max(w2, 1e-12)), 1e-6)), 2)
    res[name] = e
    print(name, json.dumps(e), flush=True)
json.dump(dict(summary=res, rows=rows), open(out, 'w'))
