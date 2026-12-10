"""Colour through the curve, second pass: hue against exposure for real subject colours.

Colours: mean chromaticity of 12 patches of the two masters (placed linear BT.709, luminance 1), named by
their OKLab hue angle. Each is scaled over -7 .. +5 stops (1 = the picture's white for the product; the same
scale for all chains) and rendered by:
  P   product finish (largest-channel shoulder at 0.8, knee, grey blend, per-channel code and contrast)
  Lc  proposed finish with the contrast curve per channel (log shoulder on luminance from 0.5 landing 30 on 1)
  Ll  proposed finish, contrast curve on luminance (one gain per pixel)
  Lr  proposed finish, contrast on luminance with the ratio power (pipe.style_ratio)
Hue drift is the OKLab hue of the output minus the hue of the scene colour, taken only where the output
chroma is over 0.02 (hue of a near-white is noise). `sat` is output chroma over the chroma of the same scene
colour shown with no curve at the same output lightness (1 = saturation kept).
"""
import json
import pathlib
import numpy as np
import rl, pipe

PATCHES = {'scarab': [(5900, 3100, 3), (5540, 3320, 3), (2700, 1500, 9), (1100, 2800, 9), (3160, 1560, 5), (2850, 3168, 21), (4700, 1250, 15)],
           'bfly8': [(1500, 2400, 21), (2400, 3300, 21), (6900, 2700, 21), (600, 500, 21), (4200, 1500, 21), (8200, 4900, 21)]}
C, LIM_TOP = 0.55, 30.0
ev = np.arange(-7, 5.01, 0.25)
out = {}
print('colour (OKLab hue, deg)        chain | hue drift: worst over the sweep, at -4 / -2 / 0 / +2 stops | saturation at -4 / -2 / 0 / +2')
worst = {k: [] for k in ('P', 'Lc', 'Ll', 'Lr', 'Ok')}
for name, patches in PATCHES.items():
    m = rl.Master(rl.SCRATCH / 'm' / name / 'master.tiff')
    lim = m.limit()
    for x, y, s in patches:
        c = m.place(m.crop(x, y, s, s)).reshape(-1, 3).astype(np.float64)
        yy = rl.luma(c)
        c = c[yy >= np.median(yy)].mean(0)
        c = c / rl.luma(c)
        h0 = float(rl.hue_chroma(c[None, :] * 0.05)[0][0])
        p = (c[None, :] * (2.0 ** ev)[:, None]).astype(np.float32)
        chains = {'P': rl.finish(p, 0.8, lim, C),
                  'Lc': pipe.finish_lum(p, 0.5, LIM_TOP, lim, C, style_on='channel'),
                  'Ll': pipe.finish_lum(p, 0.5, LIM_TOP, lim, C, style_on='luma'),
                  'Lr': pipe.finish_lum(p, 0.5, LIM_TOP, lim, C, style_on='ratio'),
                  'Ok': pipe.finish_ok(p, 0.5, LIM_TOP, C, limit=lim)}
        label = '%s %4.0f [%5.2f %5.2f %5.2f]' % (name[:4], h0, c[0], c[1], c[2])
        for tag, d in chains.items():
            lin = rl.srgb_decode(np.clip(d, 0, 1)).astype(np.float64)
            h, ch, L = rl.hue_chroma(lin)
            dh = (h - h0 + 180) % 360 - 180
            ok = ch > 0.02
            # chroma of the scene colour scaled (no curve) to the same output lightness
            lab = rl.oklab(c[None, :])
            ref = np.hypot(lab[0, 1], lab[0, 2]) / lab[0, 0] * L
            sat = ch / np.maximum(ref, 1e-9)
            w = float(np.abs(dh[ok]).max()) if ok.any() else 0.0
            worst[tag].append(w)
            sel = [int(np.argmin(np.abs(ev - e))) for e in (-4, -2, 0, 2)]
            print('%-30s %-3s |  %5.1f | %s | %s' % (label if tag == 'P' else '', tag, w,
                  ' '.join(('%6.1f' % dh[i]) if ok[i] else '   -  ' for i in sel), ' '.join('%5.2f' % sat[i] for i in sel)))
            out.setdefault(label, {})[tag] = {'worst_hue_drift': w, 'hue_drift': dh.tolist(), 'chroma': ch.tolist(), 'L': L.tolist(), 'sat': sat.tolist()}
print('worst hue drift over the 13 colours, median / max: ' + '; '.join('%s %.1f / %.1f' % (k, np.median(v), np.max(v)) for k, v in worst.items()))
res = pathlib.Path(__file__).resolve().parent / 'results'
res.mkdir(exist_ok=True)
sel4 = [int(np.argmin(np.abs(ev - e))) for e in (-4, -2, 0, 2)]
slim = {name: {tag: {'worst_hue_drift': round(v['worst_hue_drift'], 2), 'hue_drift': [round(v['hue_drift'][i], 2) for i in sel4],
                     'chroma': [round(v['chroma'][i], 4) for i in sel4], 'sat': [round(v['sat'][i], 3) for i in sel4]} for tag, v in chains.items()}
        for name, chains in out.items()}
(res / 'hue2.json').write_text(json.dumps({'ev_reported': [-4, -2, 0, 2], 'colours': slim}, indent=1))
