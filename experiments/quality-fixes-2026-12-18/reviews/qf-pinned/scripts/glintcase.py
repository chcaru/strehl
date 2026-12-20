"""qf-review-pinned: what white and lift do to one photosite, by the code's arithmetic (pinned_white, pinned_lift of
highlight-fusion.rs restated), for four cases. Raw companion samples above black, full = 16383 - 512, the companion
pin 0.98 full; the A7CR's gains of the 12-05 capture (R 1.784, G 1, B 2.573). Output: each arm's white-balanced
colour as log2 R/G, B/G and the level, against the true colour the case was built from.

    python -I glintcase.py
"""
import numpy as np

FULL = 16383.0 - 512.0
CP = 0.98 * FULL
GAIN = np.array([1.7842, 1.0, 2.5732])


def arms(true_wb):
    """true white-balanced colour (any scale) -> raw samples, clipped at the pin as the sensor does."""
    raw_true = np.asarray(true_wb, float) / GAIN
    raw = np.minimum(raw_true, CP)
    wbmax = (raw * GAIN).max()
    off = raw.copy()
    white = np.full(3, wbmax) / GAIN if raw.max() >= CP else raw
    lift = np.where((raw.max() >= CP) & (raw >= 0.9 * CP), np.maximum(raw, wbmax / GAIN), raw)
    return raw_true, off, white, lift


def ch(raw):
    wb = raw * GAIN
    return '%+.2f %+.2f  level %.2f' % (np.log2(wb[0] / wb[1]), np.log2(wb[2] / wb[1]), wb.max() / CP)


cases = {
    'green-white specular (the 12-05 core: camera WB G 1.17 x R, 1.14 x B, G 1.6 x the pin)': [0.85, 1.0, 0.88],
    'saturated blue glint, B 3 x the pin (structural blue)': [0.15, 0.3, 1.0],
    'saturated green glint, G 3 x the pin': [0.2, 1.0, 0.25],
    'violet glint, R and B over the pin, G not': [0.9, 0.35, 1.0],
}
scale = {0: 1.6, 1: 3.0, 2: 3.0, 3: 2.0}
print('case: arm  log2 R/G  log2 B/G  level (white-balanced, units of the pin)')
for k, (name, c) in enumerate(cases.items()):
    t = np.array(c) * scale[k] * CP
    raw_true, off, white, lift = arms(t)
    print(name)
    for a, v in (('true', raw_true), ('off', off), ('white', white), ('lift', lift)):
        print('   %-6s %s' % (a, ch(v)))
