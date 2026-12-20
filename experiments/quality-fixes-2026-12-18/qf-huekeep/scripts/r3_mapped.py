"""Lane qf-huekeep round 3: in the product's own dump (r3-*, uncoded), the pixels the peak's gamut map
acts on (a Rec.2020 channel over the peak or under 0 before the map: flag bit 0 for today, bit 6 for
the product's capped hue-light), and those it newly acts on; plus pixels whose largest channel ends
at the peak within 0.1 nit (sitting on the cap, not mapped beyond rounding).

usage: python r3_mapped.py <dump> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import load  # noqa: E402

for name in sys.argv[1:]:
    idx, pre, light, flg, meta = load(name)
    ab = (idx & 0x80000000) != 0
    f = flg[ab]
    t, p = (f & 1) != 0, (f & 64) != 0
    pk = meta['peak']
    lt, lp = light[0][ab].max(1), light[6][ab].max(1)
    print(f'{name}: above-white {ab.sum()}; mapped by the peak map: today {t.sum()}, hue-light {p.sum()}, '
          f'newly mapped {np.sum(p & ~t)}, no longer mapped {np.sum(t & ~p)}; largest channel within 0.1 nit of '
          f'the peak: today {np.sum(lt > pk - 0.1)}, hue-light {np.sum(lp > pk - 0.1)}')
