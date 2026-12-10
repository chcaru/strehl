"""Plant check for analyse.py: one real long frame L0 (green half-res); S = L0/4 with shot-like noise;
then L = L0 (control), L0 + offset, or L0 compressed above half the pin. analyse.pair must read
k 4 / hand-over 1 / flat curve for the control, and show each defect where it should.

  python plant.py <one ARW>
"""
import sys

import numpy as np

import analyse

g, pin, ob, white, mx = analyse.load(sys.argv[1])
rng = np.random.default_rng(1)
g = np.minimum(g, 0.95 * pin)
s = g / 4 + rng.normal(0, 1, g.shape).astype(np.float32) * np.sqrt(np.maximum(g / 4, 1) * 0.5)
S = (s.astype(np.float32), pin, ob, white, mx)
cases = {
    'control': g,
    'offset +0.004 pin': g + 0.004 * pin,
    'compress 3% at 0.6 pin': np.where(g > 0.3 * pin, g * (1 - 0.06 * np.clip((g / pin - 0.3) / 0.6, 0, 1)), g),
}
for name, L in cases.items():
    p = analyse.pair((L.astype(np.float32), pin, ob, white, mx), S)
    print('%-24s k %.4f handover %.4f sites %d shift %s' % (name, p['k'], p['handover'], p['handover_sites'], p['shift_px']))
    print('   curve', p['curve'])
