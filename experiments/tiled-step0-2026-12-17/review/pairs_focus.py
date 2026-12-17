"""Is the 1x reference at its best in the pairs used? A selection that favours the 1x picture.

Per pair: S/N of each picture in the subject band 0.09 to 0.14 cycles/close px (inside both pictures' reach), from
results/<job>.json `per_pair` (model correction). Pairs are ranked by the 1x picture's own S/N there (its best-focused
and most textured places first) and the reading is repeated on the best 3/4, 1/2 and 1/4 of them. If the headline
leaned on 1x tiles that are out of focus, it falls as the worst 1x tiles leave.

    python -I pairs_focus.py <job> <out.txt>
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import review_detail as R  # noqa: E402

here = pathlib.Path(__file__).parent / 'results'
r = json.loads((here / (sys.argv[1] + '.json')).read_text())
pp = r['per_pair']
Sc, Nc, Sw, Nw = (np.array(pp[k]) for k in ('S_close', 'N_close', 'S_wide', 'N_wide'))
m = r['m']
band = (R.MID >= 0.09) & (R.MID <= 0.14)
snr_w = Sw[:, band].sum(1) / Nw[:, band].sum(1)
snr_c = Sc[:, band].sum(1) / Nc[:, band].sum(1)
order = np.argsort(-snr_w)
out = ['%s: %d pairs; per-pair S/N in 0.09 to 0.14 cycles/close px: 1x median %.0f (p10 %.0f), close-up median %.0f; '
       'rank correlation of the two %.2f' % (sys.argv[1], len(order), np.median(snr_w), np.percentile(snr_w, 10),
                                             np.median(snr_c),
                                             np.corrcoef(np.argsort(np.argsort(snr_w)),
                                                         np.argsort(np.argsort(snr_c)))[0, 1])]
rng = np.random.default_rng(23)
for frac in (1.0, 0.75, 0.5, 0.25):
    ix = order[:max(4, int(round(frac * len(order))))]
    row = []
    for how in ('mean', 'median'):
        fc, fw = R.read(Sc, Nc, Sw, Nw, 0.5, 0.5 / m, 10.0, how, ix)[:2]
        bt = [R.read(Sc, Nc, Sw, Nw, 0.5, 0.5 / m, 10.0, how, ix[rng.integers(0, len(ix), len(ix))])[:2]
              for _ in range(300)]
        rr = np.array([a / b for a, b in bt])
        row.append('%s %.3f [%.3f, %.3f] (1x f10 %.4f)' % (how, fc / fw, np.percentile(rr, 5), np.percentile(rr, 95),
                                                          fw))
    out.append('  best %3d %% of the 1x tiles (%d pairs): %s' % (frac * 100, len(ix), '; '.join(row)))
text = '\n'.join(out) + '\n'
print(text)
with open(sys.argv[2], 'a', encoding='utf-8') as f:
    f.write(text)
