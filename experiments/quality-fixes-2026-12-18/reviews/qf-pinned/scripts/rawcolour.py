"""qf-review-pinned: colour in the RAW frames at places defined on the 12-05 masters.

    python -I rawcolour.py <off master> <white master> <ladder master> <out.txt>

Places (master pixels, window 4300..5700 x 4200..5200, both 12-05 masters):
  violet   off master: luma >= 2 and G < 0.85 min(R, B)  (the pink-violet patches)
  core     off master: G >= 5 (the fused plateau, k x pin ~ 6.7)
  flame    off master: G >= 0.4, G >= 1.6 max(R, B), within 40 px of a core pixel, and white's G at most
           0.7 of off's there (where the switch removed bright green)
  rim      white master: B >= 1.2 G and B >= 0.5, within 6 px of core, off's B < 1.2 off's G (blue-violet made
           by the switch)
Each place is a set of master quads (2 x 2 px). In each RAW frame registered with r >= 0.9 (corrcoef of log luma
at its offset, rawtruth reg), the place's quads read: share of quads with G pinned (G1 or G2 at the companion pin
0.98 of the container's range above black), R pinned, B pinned; the white-balanced colour (decoder gains, camera
RGB) as log2 R/G and log2 B/G over quads with nothing pinned, G-weighted; and G's median level in units of the
frame's own pin. Summed over frames by tier and rung (exposure ratio to the base: 1 base, ~6 the 1/15 s rung,
~30-50 the ladder's 1/125 s rung).
The ladder capture is placed on the 12-05 master by the phase correlation of the two masters' luma here.
"""
import csv
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
import rawtruth as rt  # noqa: E402

offp, whitep, ladp, outp = sys.argv[1:5]


def win(p):
    m = tifffile.memmap(p, mode='r')
    return np.asarray(m[rt.MY0:rt.MY1, rt.MX0:rt.MX1], np.float32)


off, wht, lad = win(offp), win(whitep), win(ladp)
R, G, B = off[..., 0], off[..., 1], off[..., 2]
Y = 0.2126 * R + 0.7152 * G + 0.0722 * B
core = G >= 5.0
near40 = ndi.binary_dilation(core, iterations=40)
near6 = ndi.binary_dilation(core, iterations=6)
places = {
    'violet': (Y >= 2) & (G < 0.85 * np.minimum(R, B)),
    'core': core,
    'flame': (G >= 0.4) & (G >= 1.6 * np.maximum(R, B)) & near40 & (wht[..., 1] <= 0.7 * G),
    'rim': (wht[..., 2] >= 1.2 * wht[..., 1]) & (wht[..., 2] >= 0.5) & near6 & ~(B >= 1.2 * G),
}
out = open(outp, 'w')
for k, m in places.items():
    lab, n = ndi.label(m, np.ones((3, 3), bool))
    out.write('# place %s: %d px in %d components\n' % (k, int(m.sum()), n))
    for arm, a in (('off', off), ('white', wht)):
        sel = a[m]
        out.write('#   master %s there: median R G B %s, log2 R/G %.2f B/G %.2f (sums)\n' % (
            arm, np.round(np.median(sel, axis=0), 3).tolist(), np.log2(sel[:, 0].sum() / sel[:, 1].sum()),
            np.log2(sel[:, 2].sum() / sel[:, 1].sum())))


def quadmask(m):
    h, w = m.shape[0] // 2, m.shape[1] // 2
    return m[:2 * h, :2 * w].reshape(h, 2, w, 2).any(axis=(1, 3))


qm = {k: quadmask(m) for k, m in places.items()}
# Ladder master onto the 12-05 master (luma, phase correlation).
ly = rt.logl(np.moveaxis(lad, 2, 0), 4.0)
oy = rt.logl(np.moveaxis(off, 2, 0), 4.0)
ldx, ldy, lpk = rt.phase(oy, ly)
out.write('# ladder master: content at 12-05 master (x, y) sits at ladder (x + %d, y + %d), peak %.2f\n' % (
    ldx, ldy, lpk))
qshift = {'ggs': (0, 0), 'lad': (int(round(ldx / 2)), int(round(ldy / 2)))}


def frame_rows(tag):
    reg = {int(r['frame']): r for r in csv.DictReader(open(rt.ROOT / tag / 'reg.tsv'), delimiter='\t')}
    return reg


def rung(r):
    if r['tier'] == 'base':
        return 'base'
    x = float(r['ratio'])
    if np.isnan(x):
        return 'hl-unknown'
    return 'hl-1/15' if x < 15 else 'hl-1/125'


out.write('\ncapture place rung frames quads Gpinned Rpinned Bpinned log2R/G log2B/G (unpinned quads, G-weighted)'
          ' G/pin median, p95\n')
for tag in ('ggs', 'lad'):
    reg = frame_rows(tag)
    rs = rt.rows(tag)
    ml = rt.logl(np.moveaxis(rt.master_quads(ladp if tag == 'lad' else offp), 2, 0), 4.0)
    acc = {}
    used = 0
    for n in sorted(reg):
        r = reg[n]
        q, pin = rt.quads(tag, rs[n])
        dx, dy = int(r['dx']), int(r['dy'])
        hq, wq = q.shape[1], q.shape[2]
        if dy < 0 or dx < 0 or dy + hq > ml.shape[0] or dx + wq > ml.shape[1]:
            continue
        fl = rt.logl(np.minimum(q, rt.CPIN), rt.CPIN)
        cc = np.corrcoef(ml[dy:dy + hq, dx:dx + wq].ravel(), fl.ravel())[0, 1]
        if cc < 0.9:
            continue
        used += 1
        sx, sy = qshift[tag]
        rg = rung(r)
        gp = pin[1] | pin[2]
        for k, m in qm.items():
            # master quad (mx, my) of the 12-05 window -> this capture's master quad (mx + sx, my + sy) -> frame
            # quad (mx + sx - dx, my + sy - dy)
            my, mx = np.nonzero(m)
            fx, fy = mx + sx - dx, my + sy - dy
            ok = (fx >= 0) & (fy >= 0) & (fx < wq) & (fy < hq)
            fx, fy = fx[ok], fy[ok]
            a = acc.setdefault((k, rg), {'frames': 0, 'quads': 0, 'gp': 0, 'rp': 0, 'bp': 0, 'r': 0.0, 'g': 0.0,
                                         'b': 0.0, 'lev': []})
            a['frames'] += 1
            a['quads'] += len(fx)
            a['gp'] += int(gp[fy, fx].sum())
            a['rp'] += int(pin[0][fy, fx].sum())
            a['bp'] += int(pin[3][fy, fx].sum())
            clean = ~(gp[fy, fx] | pin[0][fy, fx] | pin[3][fy, fx])
            rr, gg, bb = q[0][fy, fx][clean], q[1][fy, fx][clean], q[2][fy, fx][clean]
            a['r'] += float((rr * gg).sum())
            a['g'] += float((gg * gg).sum())
            a['b'] += float((bb * gg).sum())
            a['lev'].append(q[1][fy, fx] / rt.CPIN)
    out.write('# %s: %d frames registered with r >= 0.9\n' % (tag, used))
    for (k, rg), a in sorted(acc.items()):
        lev = np.concatenate(a['lev']) if a['lev'] else np.zeros(1)
        out.write('%s\t%s\t%s\t%d\t%d\t%.3f\t%.3f\t%.3f\t%+.2f\t%+.2f\t%.3f\t%.3f\n' % (
            tag, k, rg, a['frames'], a['quads'], a['gp'] / max(a['quads'], 1), a['rp'] / max(a['quads'], 1),
            a['bp'] / max(a['quads'], 1), np.log2(a['r'] / a['g']) if a['g'] > 0 else np.nan,
            np.log2(a['b'] / a['g']) if a['g'] > 0 else np.nan, float(np.median(lev)),
            float(np.percentile(lev, 95))))
out.close()
print(open(outp).read())
