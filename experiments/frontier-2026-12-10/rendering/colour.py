"""Camera colour without a chart: (1) the white balance read from specular cores, (2) how much of the
subject lies outside sRGB, Display P3 and Rec.2020.

  python colour.py <name> [<name> ...]

(1) A specular reflection from a dielectric (plastic, wax, chitin's outer surface) has the lamp's colour.
In a master (as-shot white balance, the decoder's D65 matrix) such cores should read R = G = B. Taken: the
brightest 0.02 % of samples (fused highlights, unclipped), their R/G and B/G medians and spread. On a
metallic or structurally coloured subject the specular is coloured, so only M1/E1 (PLA and a razor) is a
white-balance reading; the others are reported to show the difference.
(2) Share of visible subject samples (placed luminance over 1/512) with a negative channel in each space,
and by how much: the largest channel distance d = (max - min) / max at the 99th and 99.9th percentile.
"""
import json, pathlib, sys
import numpy as np
import rl

M_P3 = np.array([[0.8224621, 0.1775380, 0.0000000], [0.0331941, 0.9668058, 0.0000000], [0.0170827, 0.0723974, 0.9105199]])
M_2020 = np.array([[0.6274040, 0.3292820, 0.0433136], [0.0690970, 0.9195400, 0.0113612], [0.0163916, 0.0880132, 0.8955950]])
out = {}
for name in sys.argv[1:]:
    m = rl.Master(rl.SCRATCH / 'm' / name / 'master.tiff')
    s = np.asarray(m.px[::3, ::3], np.float32).reshape(-1, 3)
    y = rl.luma(s)
    hot = y >= np.percentile(y, 99.98)
    h = s[hot].astype(np.float64)
    rg, bg = h[:, 0] / h[:, 1], h[:, 2] / h[:, 1]
    p = m.place(s)
    vis = rl.luma(p) >= 1 / 512
    q = p[vis].astype(np.float64)
    row = {'specular_cores': {'n': int(hot.sum()), 'level_over_white': float(np.median(rl.luma(m.place(s[hot])))),
                              'R_over_G': [float(v) for v in np.percentile(rg, [10, 50, 90])], 'B_over_G': [float(v) for v in np.percentile(bg, [10, 50, 90])]}}
    print('%s: specular cores (%d samples, median %.1f x white): R/G %.3f [%.3f, %.3f]  B/G %.3f [%.3f, %.3f]'
          % (name, hot.sum(), row['specular_cores']['level_over_white'], *np.percentile(rg, [50, 10, 90]), *np.percentile(bg, [50, 10, 90])))
    for sp, M in (('sRGB', np.eye(3)), ('Display P3', M_P3), ('Rec.2020', M_2020)):
        c = q @ M.T
        neg = np.any(c < 0, -1)
        mx, mn = c.max(-1), c.min(-1)
        d = (mx - mn) / np.maximum(mx, 1e-12)
        row[sp] = {'negative_share': float(neg.mean()), 'd_p99': float(np.percentile(d, 99)), 'd_p999': float(np.percentile(d, 99.9)),
                   'far_share': float((d > 1.2).mean())}
        print('   %-10s outside (a negative channel): %.3f of visible samples; distance p99 %.2f p99.9 %.2f; beyond 1.2: %.4f'
              % (sp, neg.mean(), row[sp]['d_p99'], row[sp]['d_p999'], row[sp]['far_share']))
    out[name] = row
(pathlib.Path(__file__).resolve().parent / 'results' / 'colour.json').write_text(json.dumps(out, indent=1))
